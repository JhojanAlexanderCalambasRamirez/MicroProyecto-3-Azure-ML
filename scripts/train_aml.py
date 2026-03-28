"""Script de entrenamiento adaptado para Azure ML Job."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
from PIL import Image
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

# Azure ML monta el modelo DeiT desde HuggingFace cache
os.environ.setdefault("TRANSFORMERS_CACHE", "/tmp/hf_cache")

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VAL_RATIO = 0.15
TEST_RATIO = 0.15


def extract_embedding(image: Image.Image) -> np.ndarray:
    import torch
    import torchvision.transforms as T

    MODEL_ID = "facebook/deit-tiny-patch16-224"
    if not hasattr(extract_embedding, "_model"):
        print(f"Cargando modelo {MODEL_ID}...")
        from transformers import DeiTModel
        extract_embedding._model = DeiTModel.from_pretrained(MODEL_ID)
        extract_embedding._model.eval()
        extract_embedding._transform = T.Compose([
            T.Resize(256),
            T.CenterCrop(224),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])
        print("Modelo cargado.")

    img_rgb = image.convert("RGB")
    tensor = extract_embedding._transform(img_rgb).unsqueeze(0)
    with torch.no_grad():
        outputs = extract_embedding._model(pixel_values=tensor)
    return outputs.last_hidden_state[:, 0, :].squeeze().numpy()


def load_dataset(data_path: Path) -> tuple[np.ndarray, list[str]]:
    all_paths, all_labels = [], []
    for category_dir in sorted(data_path.iterdir()):
        if not category_dir.is_dir():
            continue
        images = [p for p in category_dir.iterdir() if p.suffix.lower() in VALID_EXTENSIONS]
        if not images:
            continue
        print(f"{category_dir.name}: {len(images)} imágenes")
        all_paths.extend(images)
        all_labels.extend([category_dir.name] * len(images))

    embeddings = []
    valid_labels = []
    for path, label in zip(all_paths, all_labels):
        try:
            img = Image.open(path)
            embeddings.append(extract_embedding(img))
            valid_labels.append(label)
        except Exception as e:
            print(f"[error] {path.name}: {e}")

    return np.array(embeddings), valid_labels


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-path", type=Path, required=True)
    parser.add_argument("--output-path", type=Path, required=True)
    args = parser.parse_args()

    print(f"Dataset: {args.data_path}")
    print(f"Output:  {args.output_path}")

    X, y = load_dataset(args.data_path)
    print(f"Total: {len(y)} imágenes | {len(set(y))} categorías")

    X_trainval, X_test, y_trainval, y_test = train_test_split(
        X, y, test_size=TEST_RATIO, random_state=42, stratify=y
    )
    val_relative = VAL_RATIO / (1.0 - TEST_RATIO)
    X_train, X_val, y_train, y_val = train_test_split(
        X_trainval, y_trainval, test_size=val_relative, random_state=42, stratify=y_trainval
    )
    print(f"Train: {len(y_train)} | Val: {len(y_val)} | Test: {len(y_test)}")

    clf = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", SVC(kernel="rbf", C=10, gamma="scale", probability=True, random_state=42))
    ])
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_val)
    macro_f1 = float(f1_score(y_val, y_pred, average="macro"))
    acc = float(accuracy_score(y_val, y_pred))
    report = classification_report(y_val, y_pred, zero_division=0)

    print(report)
    print(f"Macro-F1 (val): {macro_f1:.4f}")
    print(f"Accuracy  (val): {acc:.4f}")

    mlflow.log_metric("val_macro_f1", macro_f1)
    mlflow.log_metric("val_accuracy", acc)
    mlflow.log_param("classifier", "svm_rbf_c10")
    mlflow.log_param("train_samples", len(y_train))
    mlflow.log_param("n_classes", len(set(y)))

    args.output_path.mkdir(parents=True, exist_ok=True)
    joblib.dump({"clf": clf, "encoder": None}, args.output_path / "classifier.pkl")
    (args.output_path / "labels.json").write_text(
        json.dumps({"labels": sorted(set(y))}, ensure_ascii=False, indent=2)
    )
    (args.output_path / "val_report.txt").write_text(report)
    print(f"Modelo guardado en {args.output_path}")


if __name__ == "__main__":
    main()
