import re
from threading import RLock

import numpy as np
from pgvector.sqlalchemy import Vector
from scipy.sparse import hstack
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, normalize
from sklearn.svm import LinearSVC
from sqlalchemy import delete, select, type_coerce

from .database import ChunkRow, DocumentRow
from .fixtures import TRAIN_QUERIES

DIMENSIONS = 64


def split_text(body: str, size: int = 650, overlap: int = 80) -> list[str]:
    words = body.split()
    chunks, start = [], 0
    while start < len(words):
        end = start
        length = 0
        while end < len(words) and length + len(words[end]) + 1 <= size:
            length += len(words[end]) + 1
            end += 1
        end = max(end, start + 1)
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        back = end
        count = 0
        while back > start + 1 and count + len(words[back - 1]) + 1 <= overlap:
            back -= 1
            count += len(words[back]) + 1
        start = back
    return chunks


def terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class Retrieval:
    """Hybrid lexical/latent retrieval with a trained query-document relevance model."""

    def __init__(self, db):
        self.db = db
        self.lock = RLock()
        self.rows = []
        self.vectors = np.empty((0, DIMENSIONS))
        self.vectorizer = None
        self.svd = None
        self.ranker = None
        self.character = None
        self.character_docs = None
        self.character_titles = None
        self.prototypes = None
        self.query_words = None
        self.query_classifier = None

    def rebuild(self, session):
        with self.lock:
            docs = session.scalars(select(DocumentRow).order_by(DocumentRow.id)).all()
            rows = []
            for doc in docs:
                for index, body in enumerate(split_text(doc.body)):
                    rows.append(ChunkRow(id=f"{doc.id}:{index}", document_id=doc.id,
                                         title=doc.title, category=doc.category, body=body))
            if not rows:
                raise ValueError("At least one policy document is required")
            texts = [f"{row.title}. {row.body}" for row in rows]
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english",
                                         sublinear_tf=True)
            matrix = vectorizer.fit_transform(texts)
            n = min(DIMENSIONS, matrix.shape[0] - 1, matrix.shape[1] - 1)
            if n >= 1:
                svd = TruncatedSVD(n_components=n, random_state=17)
                reduced = svd.fit_transform(matrix)
            else:
                svd = None
                reduced = matrix.toarray()[:, :1]
            vectors = normalize(np.pad(reduced, ((0, 0), (0, DIMENSIONS - reduced.shape[1]))))
            for row, vector in zip(rows, vectors):
                row.embedding = vector.tolist()
            session.execute(delete(ChunkRow))
            session.add_all(rows)
            session.flush()
            self.rows, self.vectors = rows, vectors
            self.vectorizer, self.svd = vectorizer, svd
            self._train()

    def _query_vector(self, query):
        sparse = self.vectorizer.transform([query])
        dense = self.svd.transform(sparse) if self.svd else sparse.toarray()[:, :1]
        return normalize(np.pad(dense, ((0, 0), (0, DIMENSIONS - dense.shape[1]))))[0]

    def _feature_context(self, query, excluded=None):
        vector = self.character.transform([query])
        document_scores = (self.character_docs @ vector.T).toarray().ravel()
        title_scores = (self.character_titles @ vector.T).toarray().ravel()
        prototype_scores = (self.prototypes @ vector.T).toarray().ravel()
        if excluded is not None:
            prototype_scores[excluded] = 0
        by_document = {}
        for i, (_, document_id) in enumerate(TRAIN_QUERIES):
            by_document.setdefault(document_id, []).append(float(prototype_scores[i]))
        return document_scores, title_scores, by_document

    def _features(self, query, row, index, semantic, lexical, context):
        q, body, title = terms(query), terms(row.body), terms(row.title)
        documents, titles, prototypes = context
        nearest = sorted(prototypes.get(row.document_id, [0.0]), reverse=True)
        return [float(semantic), float(lexical), len(q & body) / max(1, len(q)),
                len(q & title) / max(1, len(title)), float(documents[index]), float(titles[index]),
                nearest[0], sum(nearest[:2]) / min(2, len(nearest))]

    def _scores(self, query):
        qv = self._query_vector(query)
        semantic = self.vectors @ qv
        qtf = self.vectorizer.transform([query])
        dtf = self.vectorizer.transform([f"{r.title}. {r.body}" for r in self.rows])
        lexical = (dtf @ qtf.T).toarray().ravel()
        return qv, semantic, lexical

    def _train(self):
        texts = [f"{r.title}. {r.body}" for r in self.rows]
        self.character = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.character.fit(texts + [q for q, _ in TRAIN_QUERIES])
        self.character_docs = self.character.transform(texts)
        self.character_titles = self.character.transform([r.title for r in self.rows])
        self.prototypes = self.character.transform([q for q, _ in TRAIN_QUERIES])
        examples = list(TRAIN_QUERIES) + [
            (text, row.document_id) for text, row in zip(texts, self.rows)
            if row.document_id in {label for _, label in TRAIN_QUERIES}
        ]
        self.query_words = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
        training_text = [q for q, _ in examples]
        word_matrix = self.query_words.fit_transform(training_text)
        char_matrix = self.character.transform(training_text)
        self.query_classifier = LinearSVC(class_weight="balanced", random_state=17)
        self.query_classifier.fit(hstack([word_matrix * 1.5, char_matrix]), [label for _, label in examples])
        x, y = [], []
        for index, (query, relevant) in enumerate(TRAIN_QUERIES):
            _, semantic, lexical = self._scores(query)
            context = self._feature_context(query, excluded=index)
            for i, row in enumerate(self.rows):
                x.append(self._features(query, row, i, semantic[i], lexical[i], context))
                y.append(int(row.document_id == relevant))
        if len(set(y)) < 2:
            self.ranker = None
            return
        self.ranker = make_pipeline(StandardScaler(), LogisticRegression(
            class_weight="balanced", random_state=17, max_iter=500))
        self.ranker.fit(x, y)

    def search(self, session, query: str, top_k: int = 3, rerank: bool = True,
               category: str | None = None):
        with self.lock:
            qv, semantic, lexical = self._scores(query)
            allowed = [i for i, row in enumerate(self.rows) if category is None or row.category == category]
            if not allowed:
                return []
            if self.db.engine.dialect.name == "postgresql":
                distance = type_coerce(ChunkRow.embedding, Vector(DIMENSIONS)).cosine_distance(qv.tolist())
                statement = select(ChunkRow.id).order_by(distance).limit(12)
                if category:
                    statement = statement.where(ChunkRow.category == category)
                ids = set(session.scalars(statement).all())
                dense_order = sorted((i for i in allowed if self.rows[i].id in ids),
                                     key=lambda i: semantic[i], reverse=True)
            else:
                dense_order = sorted(allowed, key=lambda i: semantic[i], reverse=True)[:12]
            lexical_order = sorted((i for i in allowed if lexical[i] > 0),
                                   key=lambda i: lexical[i], reverse=True)[:12]
            fused = {}
            for order in (dense_order, lexical_order):
                for rank, i in enumerate(order, start=1):
                    fused[i] = fused.get(i, 0.0) + 1 / (60 + rank)
            candidates = sorted(fused, key=lambda i: (-fused[i], self.rows[i].id))[:8]
            scores = dict(fused)
            if rerank and self.ranker is not None and candidates:
                context = self._feature_context(query)
                features = [self._features(query, self.rows[i], i, semantic[i], lexical[i], context)
                            for i in candidates]
                probabilities = self.ranker.predict_proba(features)[:, 1]
                query_features = hstack([self.query_words.transform([query]) * 1.5,
                                         self.character.transform([query])])
                margins = self.query_classifier.decision_function(query_features)[0]
                logits = np.exp((margins - max(margins)) / 0.3)
                class_scores = dict(zip(self.query_classifier.classes_, logits / sum(logits)))
                for i, probability in zip(candidates, probabilities):
                    label_score = class_scores.get(self.rows[i].document_id)
                    scores[i] = float(probability) if label_score is None else (
                        0.8 * float(label_score) + 0.2 * float(probability))
                candidates.sort(key=lambda i: (-scores[i], self.rows[i].id))
            return [{"id": self.rows[i].id, "document_id": self.rows[i].document_id,
                     "title": self.rows[i].title, "category": self.rows[i].category,
                     "excerpt": self.rows[i].body, "score": round(float(scores[i]), 4)}
                    for i in candidates[:top_k]]
