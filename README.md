source .venv/bin/activate

Running it
uvicorn app.main:app --reload

Or just to try it out without open search

uvicorn app.local:app --reload

Adding the demo docs

Create the index called documents
```bash
curl -X PUT "http://localhost:9200/documents" \
  -H "Content-Type: application/json" \
  -d '{
    "mappings": {
      "properties": {
        "title":   { "type": "text" },
        "url":     { "type": "keyword" },
        "snippet": { "type": "text" },
        "body":    { "type": "text" },
        "keywords":{ "type": "text" }
      }
    }
  }'
  ```

  Add the demo documents
  ```bash
  curl -X POST "http://localhost:9200/documents/_doc/1" \
  -H "Content-Type: application/json" \
  -u admin:admin \
  -d '{
    "title": "Employee Onboarding Guide",
    "url": "https://docs.example.com/hr/employee-onboarding-guide",
    "snippet": "Overview of first-week setup, benefits enrollment, equipment requests, and required training for new hires.",
    "body": "This guide covers first-week setup, benefits enrollment, required training, laptop provisioning, and payroll setup.",
    "keywords": ["employee", "onboarding", "guide", "training", "new hire", "hr"]
  }'

curl -X POST "http://localhost:9200/documents/_doc/2" \
  -H "Content-Type: application/json" \
  -u admin:admin \
  -d '{
    "title": "API Authentication Standards",
    "url": "https://docs.example.com/engineering/api-authentication-standards",
    "snippet": "Authentication patterns for internal and external APIs including OAuth, token rotation, and service account guidance.",
    "body": "This standard covers OAuth flows, API keys, service accounts, secret rotation, and token handling across environments.",
    "keywords": ["api", "authentication", "oauth", "token", "security", "engineering"]
  }'

curl -X POST "http://localhost:9200/documents/_refresh" -u admin:admin
  ```

  