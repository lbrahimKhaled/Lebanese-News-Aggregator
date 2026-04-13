# Lebanese News Aggregator (LNA)
A transparent news aggregation platform for the Lebanese community. LNA collects, clusters, and presents news from multiple Lebanese outlets in a unified, unbiased interface.
## Features
- **Multi-source aggregation** – Collects news from major Lebanese news outlets
- **Event clustering** – Groups related articles to eliminate redundancy
- **Smart summaries** – Auto-generated titles and concise article summaries
- **Full transparency** – Original sources linked for verification
- **Bilingual support** – English and Arabic content
## Architecture
**Backend** (Python)
- FastAPI application lna-app) for REST API
- News crawlers lna-crawlers) for data collection
- Database models & utilities lna-db) for data management
- Azure Functions for serverless crawler execution
**Frontend** (TypeScript/React)
- Vite-based UI with React components
- Responsive design with Arabic/English language support
**Infrastructure**
- Monorepo structure using Poetry for Python dependency management
- Development tools: Ruff (linting/formatting), Pyright (type checking)
- Automated CI/CD with GitHub Actions
## Automatic Deployment
The repository includes GitHub Actions workflows .github/workflows/) that automatically deploy the backend to Azure Functions on every push to main:
- **Crawler deployment**: total_work_flow.yml – Bundles Python modules, generates requirements, and deploys to Azure Function App CRAWLER1
- Uses poetry export to resolve dependencies across the monorepo
- Requires AZURE_FUNCTIONAPP_PUBLISH_PROFILE secret configured in GitHub
## Quick Start

See [backend](backend/README.md) and [frontend](frontend/README.md) README files for detailed setup instructions.

## Note
This project was developed collaboratively by 6 different AUB students, myself included, under the mentorship of Hadi Kotaich as part of the AUB ACM Alumni-Led Projects initiative. While the project is currently paused and not deployed, all features remain fully functional in the frozen codebase.

The original repo is private, this is a bare copy.
