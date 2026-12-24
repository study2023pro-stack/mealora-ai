# Intent model architecture

```mermaid
flowchart LR
    A["Normalized text (batch, 1)"] --> B["TextVectorization (batch, 24)"]
    B --> C["Embedding with padding mask"]
    C --> D["Bidirectional LSTM"]
    D --> E["Dense ReLU"]
    E --> F["Dropout during training"]
    F --> G["Dense Softmax (batch, 12)"]
```

The BiLSTM learns associations between words and their order in short, fully available messages. One recurrent direction starts at the beginning and the other starts at the end. Their final representations are concatenated. The ReLU layer combines those features before dropout regularization and the 12-way softmax classifier. [Keras Bidirectional](https://keras.io/api/layers/recurrent_layers/bidirectional/).

The model takes a rank-two string tensor with one normalized message per row. The vectorizer splits on whitespace and maps each token to a training vocabulary index. Its vocabulary limit is 2,000 including padding (0) and OOV (1). Right padding is masked. Long inputs keep their first 24 tokens. For example, Phase 04 preprocessing preserves the words and amounts in `no butter under 120 mad.`. The vectorizer sees tokens `no`, `butter`, `under`, `120` and `mad.`. Punctuation stays attached to adjacent tokens, so spelling and punctuation variants may be unknown. Training copies the adapted vocabulary, in ID order, into the saved Keras layer configuration to preserve Unicode across operating-system code pages. [Keras TextVectorization](https://keras.io/api/layers/preprocessing_layers/text/text_vectorization/).

The fixed data mapping encodes labels as sparse integers. Each output column uses that index, and decoding reverses the same mapping. [Mapping](../../data/processed/intents/label_mapping.json).

## Inference

```python
from src.ai.inference import load_model

classifier = load_model()
result = classifier.predict_intent("I have lentils left over. What can I cook?")
```

`predict_batch` applies the same preprocessing and returns results in input order. A blank or punctuation-only message returns no class score and requests abstention. Invalid input types raise `ValueError`. All-unknown token sequences are marked low confidence, as are scores below the saved threshold. The callback-independent API is suitable for a later Streamlit resource cache.

Load the Keras artifact only from a trusted checkout or verified release. The loader checks its SHA-256, mapping, version and output shape before using predictions. Keras loads with `safe_mode=True` and `compile=False`. Within the process, the loaded object is cached by bundle path. Treat release bundles as immutable and start a new process when switching versions. [Keras model saving and loading](https://keras.io/api/models/model_saving_apis/model_saving_and_loading/).

## Reproduction

The trainer uses only checked training and validation data. It derives the 24-token length from the training maximum and selects a checkpoint using validation macro F1. Each run restores the epoch with the smallest validation loss. The selected artifact, validation confidence policy and configuration are written before the final evaluator opens test or challenge CSVs. The existing offline data-integrity command audits all files separately.

Training writes the layer summary and exact configuration to `models/metadata/` within the output bundle, and the experiment results to `evaluation/metrics/`.

On native Windows, the supported TensorFlow path is CPU. A long workspace can exceed Windows' path limit when pip extracts bundled TensorFlow headers. If that happens, temporarily map an unused drive letter to the current project root, install into the same project-local environment and remove the mapping afterwards.

```powershell
$project = (Get-Location).ProviderPath
if (Test-Path -LiteralPath 'M:\') { throw 'Drive M: is already in use' }
subst.exe M: $project
if ($LASTEXITCODE -ne 0) { throw 'Could not map the project drive' }
try {
    & 'M:\.venv\Scripts\python.exe' -m pip install -r 'M:\requirements-dev.txt'
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
} finally {
    subst.exe M: /d
}
```

Use `pip check` and the fresh-process prediction check afterwards. [TensorFlow installation guidance](https://www.tensorflow.org/install/pip).
