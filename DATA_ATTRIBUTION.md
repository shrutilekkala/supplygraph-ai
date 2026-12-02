# Data and model attribution

## FreshRetailNet-50K

- Developer: Dingdong-Inc
- Source: https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K
- Dataset revision used by the benchmark: `c374e85975c82816c495acfa904cc55ab14a47d3`
- License: Creative Commons Attribution 4.0 International (CC BY 4.0)
- Paper: *FreshRetailNet-50K: A Stockout-Annotated Censored Demand Dataset for Latent Demand Recovery and Forecasting in Fresh Retail*, arXiv:2505.16319
- Use in this repository: a 100-row sample was processed for the chronological forecasting benchmark. Raw data is ignored and not redistributed. The sample checksum and retrieval metadata are recorded in `data/provenance/freshretailnet_sample.json`.

FreshRetailNet is kept separate from the configurable operational network; the two sources are not presented as records from one business.

## Hugging Face models

The evaluation reports record exact model identifiers and revisions. Model weights are not committed and remain subject to their upstream licenses and terms:

- `Qwen/Qwen2.5-0.5B-Instruct`
- `sentence-transformers/all-MiniLM-L6-v2`
- `sentence-transformers/paraphrase-MiniLM-L3-v2`

## Repository fixtures

Operational network records, supplier communications, purchase orders, and ERP receipts in this repository are configurable evaluation fixtures and do not contain private company data.
