# Deployment Guide

## Local
Run with:
```bash
streamlit run app.py
```

## Online
Upload these files to GitHub and deploy through Streamlit Community Cloud:
- app.py
- requirements.txt
- knowledge_base.json
- audience_knowledge.json
- campaign_playbooks.json
- sample_operational_data.csv
- README.md

## Production note
For real IASP Australia use, add:
- authentication
- role-based permissions
- audit logs
- secure API connectors
- platform-managed secrets
- knowledge-base review workflow
