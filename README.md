# Shipping Portal

Upload shipping PDFs (bills of lading, invoices), extract structured shipping data, compute a confidence score, and view an annotated PDF with highlighted source regions.

## Prerequisites

- **Python 3.11+** (3.14 works with the included venv)
- **Node.js 18+** via [nvm](https://github.com/nvm-sh/nvm) (recommended)

## Running the project

You need **two terminals** — one for the backend API and one for the frontend.

### 1. Backend (FastAPI)

```bash
cd backend

# Create and activate a virtual environment (first time only)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies (first time only)
pip install -r requirements.txt

# Start the API server
uvicorn main:app --reload --port 8000
```

- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs

### 2. Frontend (Next.js)

```bash
cd frontend

# Use Node via nvm (first time only — reload shell after updating ~/.zshrc)
source ~/.zshrc

# Install dependencies (first time only)
npm install

# Configure API URL (first time only)
cp .env.local.example .env.local

# Start the dev server
npm run dev
```

- App: http://localhost:3000

### 3. Try it

1. Open http://localhost:3000
2. Drag and drop a PDF shipping document
3. View the extracted fields, confidence score, and highlighted PDF
4. Click **Open detail view** to persist the result at `/pdf/{id}`

### Example API usage

```bash
# Upload a PDF
curl -X POST http://localhost:8000/pdf \
  -F "file=@/path/to/document.pdf"

# List stored PDFs
curl http://localhost:8000/pdf

# Get parsed data for a document
curl http://localhost:8000/pdf/{pdf_id}

# Download highlighted PDF
curl http://localhost:8000/pdf/{pdf_id}/highlighted_pdf --output highlighted.pdf
```

---

## Design

### Project structure

```
shipping_portal/
├── backend/
│   ├── main.py           # FastAPI app and REST endpoints
│   ├── parser.py         # pdfplumber extraction + regex/heuristics
│   ├── highlighter.py    # PyMuPDF highlight annotations
│   ├── confidence.py     # Confidence score calculation
│   ├── models.py         # Pydantic shipping schemas
│   ├── db_models.py      # SQLAlchemy ORM (PdfDocument)
│   ├── database.py       # Engine, sessions, schema migration
│   └── requirements.txt
└── frontend/
    ├── app/
    │   ├── page.tsx              # Upload + inline results
    │   ├── pdf/[id]/page.tsx     # Stored document detail view
    │   └── layout.tsx
    └── app/src/
        ├── components/           # PdfUpload, PdfViewer, ShippingFields, …
        └── lib/
            └── api.ts            # Typed fetch client for the backend
```

### Architecture

```
Browser (Next.js)
    │  POST /pdf (multipart)
    │  GET  /pdf/{id}
    │  GET  /pdf/{id}/highlighted_pdf
    ▼
FastAPI (main.py)
    ├── parser.py      → extract fields + bounding boxes (pdfplumber)
    ├── highlighter.py → annotate PDF at matched regions (PyMuPDF)
    ├── confidence.py  → score based on missing fields
    └── SQLite         → store original PDF, highlighted PDF, parsed JSON
```

### Key design decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **Backend framework** | FastAPI | Native async, automatic OpenAPI docs, Pydantic validation, simple file uploads |
| **Frontend framework** | Next.js (App Router) | File-based routing, React Server/Client components, straightforward dev experience |
| **PDF text extraction** | pdfplumber | Returns word/line bounding boxes needed for highlight provenance |
| **PDF annotation** | PyMuPDF (`fitz`) | Writes highlight annotations back into the PDF bytes |
| **Parsing strategy** | Regex + table heuristics | Offline, deterministic, no external API keys; works well on labeled BOL/invoice templates |
| **File storage** | PDF bytes in SQLite (`LargeBinary`) | Simple dev setup, no S3 dependency for v1 |
| **Database** | SQLite + SQLAlchemy | Zero-config local persistence; schema auto-created on startup |
| **Confidence scoring** | Start at 100, −7 per missing field | Transparent penalty model over top-level fields and line-item sub-fields |
| **All shipping fields optional** | No required Pydantic fields | Real PDFs vary widely; missing data lowers confidence instead of failing validation |
| **Highlighted PDF delivery** | Blob URL in iframe | Avoids bundling PDF.js; backend streams annotated bytes directly |
| **CORS** | `localhost:3000` only | Matches local Next.js dev server |

### Shipping model

All fields are optional:

- `bill_of_lading_number`, `invoice_number`
- `shipper_name`, `shipper_address`
- `consignee_name`, `consignee_address`
- `line_items[]` — `quantity`, `description`, `value`, `hts_code`
- `total_value_of_goods`

### API endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/pdf` | Upload PDF → parse → highlight → store |
| `GET` | `/pdf` | List all stored documents |
| `GET` | `/pdf/{id}` | Document metadata + parsed shipping data + score |
| `GET` | `/pdf/{id}/highlighted_pdf` | Stream annotated PDF |
| `GET` | `/pdf/{id}/confidence_score` | Confidence score only |

### Known limitations 

- Text-layer PDFs only — scanned/image PDFs require OCR (not included)
- Heuristic parsing is brittle on unstructured or multi-vendor layouts
    - Relied solely on the expectation of some existing fields and the use of regex relies solely on text not structure so breaks in cases where PDF are formatted differently (like a form )
- Line-item table rows use placeholder bboxes; highlights may not cover individual rows
- No authentication or multi-tenant support

### Assumptions

- Working with the expectation the PDFs are small so removed all limits to size 
- Wanted to build a quick parser so leaned on regex with the and have clear consisutent layouts 
- relied on first match wins, so the total may not be the actual total but the sub total, but assumed that it would lead to some missing fields which would impact the confidence score 


### Improvements

- With more time, instead of regex use an LLM extraction, + some regex rules to validate and highlight via text search in pdf 
- Implement a stronger confidence score calculation  with the new parser extractor (weights dependent on exact match duzzy match or if validator is missing)
-Introduce some more features like login and authorization, so each shipping operations would have a view of just their invoices uploaded
- allow for editing of fields on the page as well as highlighting and capturing these corrections so we can use the corrections as context 
