# Tóm tắt LightRAG & Kế hoạch Deploy cho Team CSKH

---

## 1. Tổng quan Dự án & Mục tiêu

Dự án nhằm nghiên cứu và đánh giá **LightRAG** - một framework Retrieval-Augmented Generation (RAG) nâng cao kết hợp giữa **Đồ thị Kiến thức (Knowledge Graph)** và **Vector Search**.

Mục tiêu chính là sử dụng LightRAG làm nền tảng để xây dựng hệ thống tra cứu tri thức tự động cho con **AI Agent CSKH** và nhân viên hỗ trợ của công ty, phục vụ cho việc đọc và truy vấn các tài liệu quy trình, chính sách, URD phức tạp.

---

## 2. Đánh giá Độ phù hợp Kỹ thuật

|  STT  | Tiêu chí kỹ thuật                | Mức độ đáp ứng  | Đánh giá chi tiết                                                                                                          |
| :---: | :------------------------------- | :-------------: | :------------------------------------------------------------------------------------------------------------------------- |
| **1** | **Kiến trúc Client-Server**      | **✅ Đạt 100%** | Backend **FastAPI** và Frontend **React 19** hoàn toàn tách biệt, giao tiếp qua HTTP REST API.                             |
| **2** | **Đa định dạng tài liệu**        | **✅ Đạt 100%** | Hỗ trợ `.docx`, `.pdf`, `.md`, `.xlsx`, `.pptx` và hỗ trợ các external engines (**IBM Docling**, **MinerU**).              |
| **3** | **Độ chính xác cao & Trích dẫn** | **✅ Đạt 100%** | Đồ thị Knowledge Graph + Vector DB hạn chế tối đa ảo giác (hallucination), hỗ trợ đính kèm nguồn trích dẫn.                |
| **4** | **Tối ưu Token & Tốc độ**        | **✅ Đạt 90%**  | Có LLM Response Cache, giới hạn token cứng. Chạy bất đồng bộ (`async/await`) và hỗ trợ Streaming response (`stream=True`). |
| **5** | **Hiểu Bảng & Hình ảnh**         | **✅ Đạt 90%**  | Bóc tách cấu trúc bảng biểu (Markdown Table) tốt khi tích hợp adapter Docling / MinerU.                                    |

---

## 3. Phân tích Kiến trúc Chi tiết

### 3.1. Kiến trúc Client-Server Tách biệt

- **Backend (Server)**: Xây dựng trên FastAPI (`lightrag/api/`), cung cấp toàn bộ REST API cho việc nạp tài liệu, truy vấn và quản lý đồ thị.
- **Frontend (Client)**: Xây dựng bằng React 19 + TypeScript + Vite (`lightrag_webui/`), hoạt động hoàn toàn độc lập với backend qua REST API.

### 3.2. Động cơ Parse Tài liệu (Parsing Engines)

LightRAG quản lý parser dạng Adapter/Plugin (`lightrag/parser/`):

- **`native`**: Động cơ mặc định chạy nội bộ bằng Python (`python-docx`, `pypdf`, `openpyxl`), hỗ trợ tính năng **Smart Heading Detection** tự động dựng lại cấu trúc Markdown.
- **`docling`**: Tích hợp service **IBM Docling** chuyên xử lý các tài liệu URD chứa **bảng biểu phức tạp (Complex Tables)** và bảo toàn Layout.
- **`mineru`**: Tích hợp service **MinerU / Magic-PDF** chuyên OCR hình ảnh, đọc PDF scan và trích xuất công thức.

### 3.3. Luồng Nạp Dữ Liệu Hợp Nhất (Unified Ingestion Pipeline)

Luồng nạp dữ liệu từ file thô đến Database diễn ra qua các bước:

1. **Parsing**: Chuyển đổi file `.docx`/`.pdf` thành văn bản Markdown chuẩn.
2. **Chunking**: Cắt Markdown thành các đoạn nhỏ (`TextChunk`).
3. **Chunk Storage**: Lưu văn bản vào KV Storage và lưu Vector Embedding vào `chunks_vdb`.
4. **Graph Extraction**: LLM đọc từng Chunk bóc tách các **Entity** (Thực thể) và **Relationship** (Mối quan hệ).
5. **Graph & Embedding Storage**: Nối các nút/cạnh vào Graph DB, đồng thời tạo Vector Embedding cho Tên & Mô tả của Entity/Relationship để lưu vào Vector DB.

### 3.4. 4 Tầng Lưu Trữ (Storage Layers)

LightRAG quản lý 4 tầng lưu trữ độc lập qua interface chuẩn, hỗ trợ thay đổi Database qua cấu hình:

1. **`KV_STORAGE`**: Lưu Text Chunks gốc, Metadata và LLM Response Cache. _(Hỗ trợ: JSON, PostgreSQL, Redis, MongoDB)_.
2. **`VECTOR_STORAGE`**: Lưu Vector Embeddings (Chunk, Entity, Relationship). _(Hỗ trợ: NanoVectorDB, PGVector, Qdrant, Milvus, FAISS)_.
3. **`GRAPH_STORAGE`**: Lưu mạng lưới Đồ thị và Tóm tắt Cụm chủ đề. _(Hỗ trợ: NetworkX, Neo4j, PostgreSQL, Memgraph)_.
4. **`DOC_STATUS_STORAGE`**: Quản lý trạng thái nạp file (`PENDING`, `PROCESSED`, `FAILED`) và hash khử trùng lặp file. _(Hỗ trợ: JSON, PostgreSQL, Redis)_.

### 3.5. 5 Chế Độ Truy Vấn (Query Modes)

- **`naive`**: RAG truyền thống (Vector Search trực tiếp trên Text Chunks).
- **`local`**: Truy vấn tập trung vào các Entity cụ thể và các điểm lân cận 1-2 hops trên Graph.
- **`global`**: Truy vấn dựa trên bài tóm tắt các Cụm chủ đề (Community Summaries) cho câu hỏi tổng quan.
- **`hybrid`**: Phối hợp `Local Graph` + `Global Graph`.
- **`mix` (Khuyên dùng)**: Kết hợp **`Local Graph` + `Naive Vector Search` + Reranker Model**, mang lại độ chính xác cao nhất cho bài toán CSKH.

---

## 4. So sánh Chi tiết: LightRAG vs LLM Wiki

### 4.1. Bảng So Sánh Kỹ Thuật

| Tiêu chí so sánh                      | LightRAG                                                                                                                          | LLM Wiki                                                                                                                                |
| :------------------------------------ | :-------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------- |
| **Kiến trúc cốt lõi (Core Paradigm)** | **Enterprise Graph RAG Framework**: Bóc tách Entity/Relation trực tiếp ở tầng dữ liệu, tạo Knowledge Graph & Vector DB thực thụ.  | **Personal Wiki Vault**: LLM đọc tài liệu rồi tự viết lại thành các bài Wiki Markdown kết nối kiểu Obsidian (`[[wikilink]]`).           |
| **Độ chính xác & Trích dẫn**          | **Giữ nguyên 100% gốc**: Truy vấn trực tiếp trên Chunks gốc + Đồ thị thực thể, hạn chế tối đa ảo giác, dẫn chứng nguồn chuẩn xác. | **Nguy cơ biến tấu**: Phụ thuộc vào việc LLM tự tổng hợp/viết lại bài Wiki, dễ bị bỏ sót hoặc bóp méo chi tiết kỹ thuật/bảng biểu thô.  |
| **Khả năng mở rộng Production**       | **Hệ thống Enterprise**: Server FastAPI độc lập, hỗ trợ DB chuyên dụng (PostgreSQL, Neo4j, Qdrant, Redis), chạy Async song song.  | **Ứng dụng Desktop Cá nhân**: Dựa trên ứng dụng Tauri/Desktop cá nhân, dùng CSDL local (LanceDB), thiếu hạ tầng DB phân tán.            |
| **Hiệu năng & Chi phí Token**         | **Tối ưu chi phí**: Trích xuất Đồ thị 1 lần. Truy vấn bằng `mix` mode rất nhanh, chính xác và tiết kiệm token.                    | **Tốn kém Token**: Mỗi lần nạp file, LLM phải biên soạn lại toàn bộ bài Wiki (Chain-of-Thought), tốn kém token và chậm khi dữ liệu lớn. |
| **Tích hợp CSKH & MCP Server**        | **Rất dễ dàng**: Bản chất là REST API Server, chỉ cần bọc MCP Server trỏ vào endpoint `/query` cho Agent CSKH gọi.                | **Phức tạp**: Kiến trúc bị ràng buộc chặt với trải nghiệm UI Wiki cá nhân, khó đóng gói thành Service Backend tập trung.                |

### 4.2. Kết luận & Lý do lựa chọn LightRAG làm nền tảng phát triển

> **Kết luận**: **LightRAG** vượt trội hơn hẳn **LLM Wiki** đối với bài toán doanh nghiệp nhờ kiến trúc Server chuẩn mực, khả năng kết hợp **Knowledge Graph + Vector Search** giữ nguyên vẹn 100% dữ liệu gốc (tránh ảo giác), khả năng mở rộng trên các Database thực thụ (PostgreSQL/Neo4j) và dễ dàng đóng gói thành **MCP Server** cho Agent CSKH; trong khi LLM Wiki chỉ phù hợp làm ứng dụng quản lý ghi chú cá nhân (Personal Knowledge Base/Obsidian) do chi phí token biên soạn bài viết quá cao và phụ thuộc vào việc LLM tự tổng hợp lại văn bản.

---

## 5. Kế hoạch & Các Công việc Cần Làm Để Deploy Cho Team CSKH

### 5.1. Phân quyền & Bảo mật (Auth & RBAC)

- **Hiện trạng gốc**: Server quản lý theo `workspace`, mặc định chưa phân quyền (bất kỳ client nào kết nối cũng được phép upload/xóa file `/documents/clear`).
- **Giải pháp nâng cấp**:
  - Tận dụng JWT Auth sẵn có (`lightrag/api/auth.py`) để phân chia 2 nhóm vai trò (`role`):
    1. **Quyền Admin (`role = admin`)**: Dành riêng cho nhóm Quản trị tri thức (Knowledge Manager) dùng WebUI để nạp, kiểm tra status, cập nhật hoặc xóa tài liệu URD chính thức.
    2. **Quyền Agent / User (`role = agent` / `role = user`)**: Dành cho con AI Agent CSKH (kết nối qua MCP Server) và App CSKH nội bộ. Nhóm này chỉ được cấp phép gọi các API truy vấn (`/query`, `/query/context`), bị cấm hoàn toàn các thao tác nạp/xóa tài liệu.
  - Tích hợp Token/API Key Read-Only cố định cho MCP Server.

### 5.2. Tích hợp Custom URD Parser

- Tài liệu URD của công ty chứa nhiều cấu trúc bảng biểu phức tạp và hình ảnh đặc thù. Hệ thống sẽ được tích hợp thêm một bộ **Custom URD Parser** (kết hợp thư viện Docling và các luật bóc tách nghiệp vụ riêng) trực tiếp vào tầng Parser của LightRAG (`lightrag/parser/`).
- Giúp đảm bảo toàn bộ tài liệu được bóc tách và chuẩn hóa sang Markdown một cách chính xác nhất theo đúng nhu cầu công ty, hoàn toàn chủ động dữ liệu đầu vào mà không bị phụ thuộc vào bộ parser gốc.

### 5.3. Đóng gói Container & Chuyển đổi Hạ tầng (Dev Mode vs Production)

- **Đóng gói Docker**: Tận dụng `Dockerfile` và `docker-compose.yml` có sẵn của repo để đóng gói FastAPI Server + WebUI + các Database phụ trợ.
- **Bảng chuyển đổi thành phần hạ tầng (Dev vs Production)**:

| Thành phần Hạ tầng                  | Chế độ Dev / Mặc định (Hiện tại)               | Chế độ Production (Dự kiến chuyển đổi)         | Lý do chuyển đổi                                                             |
| :---------------------------------- | :--------------------------------------------- | :--------------------------------------------- | :--------------------------------------------------------------------------- |
| **Hệ thống Server**                 | Uvicorn chạy trực tiếp (`uv run`)              | Docker Container / Gunicorn Multi-Workers      | Tối ưu hiệu năng, tự động restart khi crash, dễ mở rộng.                     |
| **Lưu văn bản thô (KV Storage)**    | File JSON cục bộ (`kv_store_text_chunks.json`) | **PostgreSQL** (`PGKVStorage`) hoặc Redis      | Tránh nghẽn file-lock khi nhiều user/agent cùng nạp/hỏi dữ liệu.             |
| **Lưu Vector Embeddings**           | NanoVectorDB (File nén cục bộ)                 | **PostgreSQL (pgvector)** hoặc Qdrant / Milvus | Tăng tốc độ tìm kiếm vector khi dữ liệu lớn, hỗ trợ sao lưu backup.          |
| **Lưu Đồ thị (Graph Storage)**      | NetworkX (File `.graphml` cục bộ)              | **Neo4j** (`Neo4JStorage`) hoặc PostgreSQL     | Truy vấn mạng lưới thực thể tốc độ cao, hỗ trợ trực quan hóa đồ thị.         |
| **Quản lý Tiến trình (Doc Status)** | File JSON cục bộ (`kv_store_doc_status.json`)  | **PostgreSQL** (`PGDocStatusStorage`)          | Đảm bảo tính toàn vẹn dữ liệu, không bị hỏng file nếu rủi ro cúp điện/crash. |
