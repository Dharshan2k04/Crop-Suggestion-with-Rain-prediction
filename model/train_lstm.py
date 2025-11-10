# model/train_lstm.py
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import EarlyStopping
from tensorflow.keras import regularizers
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
import os

DATA_PATH = "../data/Crop_recommendation.csv"
MODEL_OUT = "crop_lstm_model.h5"
SCALER_OUT = "scaler.save"
LABEL_OUT = "label_encoder.save"

def load_data(path=DATA_PATH):
    df = pd.read_csv(path)
    features = ["N","P","K","temperature","humidity","ph","rainfall"]
    df = df.dropna(subset=features + ["label"])
    X = df[features].values
    y = df["label"].values
    return X, y

def prepare_sequences(X, timesteps=1):
    return X.reshape((X.shape[0], timesteps, X.shape[1]))

def build_model(input_shape, num_classes):
    model = Sequential()
    model.add(LSTM(128, input_shape=input_shape, return_sequences=False))
    model.add(Dropout(0.5))  # increased dropout
    model.add(Dense(64, activation="relu", kernel_regularizer=regularizers.l2(0.001)))
    model.add(Dense(num_classes, activation="softmax"))
    model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
    return model

def plot_training_curves(history):
    # Accuracy plot
    plt.figure(figsize=(12, 5))
    plt.subplot(1,2,1)
    plt.plot(history.history['accuracy'], label='Train Accuracy')
    plt.plot(history.history['val_accuracy'], label='Validation Accuracy')
    plt.xlabel('Epoch')
    plt.ylabel('Accuracy')
    plt.title('Training vs Validation Accuracy')
    plt.legend()

    # Loss plot
    plt.subplot(1,2,2)
    plt.plot(history.history['loss'], label='Train Loss')
    plt.plot(history.history['val_loss'], label='Validation Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.title('Training vs Validation Loss')
    plt.legend()

    plt.show()

def main():
    X, y = load_data()
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    le = LabelEncoder()
    y_enc = le.fit_transform(y)
    y_cat = to_categorical(y_enc)

    X_seq = prepare_sequences(X_scaled, timesteps=1)
    X_train, X_val, y_train, y_val = train_test_split(
        X_seq, y_cat, test_size=0.15, random_state=42, stratify=y_enc
    )

    model = build_model((X_seq.shape[1], X_seq.shape[2]), y_cat.shape[1])
    model.summary()

    # Early stopping
    es = EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)

    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=50,
        batch_size=32,
        callbacks=[es],
        verbose=1
    )

    # Plot training curves
    plot_training_curves(history)

    # Evaluate final accuracy
    train_loss, train_acc = model.evaluate(X_train, y_train, verbose=0)
    val_loss, val_acc = model.evaluate(X_val, y_val, verbose=0)
    print(f"\nFinal Training Accuracy: {train_acc*100:.2f}%")
    print(f"Final Validation Accuracy: {val_acc*100:.2f}%")

    # Predictions & metrics
    y_val_pred = model.predict(X_val)
    y_val_classes = np.argmax(y_val_pred, axis=1)
    y_true = np.argmax(y_val, axis=1)

    print("\nClassification Report:")
    print(classification_report(y_true, y_val_classes, target_names=le.classes_))
    print("Validation Accuracy:", accuracy_score(y_true, y_val_classes))

    # Confusion Matrix
    cm = confusion_matrix(y_true, y_val_classes)
    plt.figure(figsize=(12, 10))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=le.classes_, yticklabels=le.classes_)
    plt.xlabel("Predicted")
    plt.ylabel("True")
    plt.title("Confusion Matrix")
    plt.show()

    # Save artifacts
    model.save(MODEL_OUT)
    joblib.dump(scaler, SCALER_OUT)
    joblib.dump(le, LABEL_OUT)
    print("✅ Saved:", MODEL_OUT, SCALER_OUT, LABEL_OUT)

if __name__ == "__main__":
    main()
