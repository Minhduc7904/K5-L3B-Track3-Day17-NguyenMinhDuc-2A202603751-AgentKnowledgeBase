# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên** Nguyễn Minh Đức · **MSSV** 2A202603751 · **Provider** `openai` · **Strong / fast** `gpt-4.1-mini` / `gpt-4.1-mini`

## 0. Đọc repo

Sáu hệ thống dùng chung 25 câu, model sinh và thang điểm judge. Các hệ thống có truy xuất dùng cùng hàm `generate()`. `llm.imap()` đặt `Usage` riêng cho từng thread, rồi `_merge()` cộng số gọi, token và thời gian vào luồng cha dưới khóa. Cache hit ghi lại token và thời gian gọi gốc. Benchmark lấy giá trị lớn hơn giữa thời gian thực và thời gian LLM đã ghi, đồng thời tách chi phí chấm điểm khỏi chi phí trả lời.

Mỗi trang có `url`, `title`, `section`, `prev`, `next`, `links`, `symbols`, `slug` và `markdown`. `next` tạo cạnh `NEXT` và được `follow_links` trả thêm khi có. `prev` lưu hướng điều hướng ngược trong metadata. `links` cấp dữ liệu cho `follow_links` và `LINKS_TO`. `symbols` tạo `MENTIONS` và `MEMBER_OF`.

Tập câu gồm 13 single-hop, 4 multi-hop, 3 cross-component, 2 aggregation, 1 conflict và 2 unanswerable. Giải thích hồi cứu là flat có thể hụt ở multi-hop và conflict vì bằng chứng nằm rải rác. Phép đối chiếu ở mục 7 mang tính mô tả vì giả thuyết được viết sau khi có kết quả.

## 1. Khám phá corpus

| Section | Trang | Section | Trang |
|---|---:|---|---:|
| about | 5 | basics | 8 |
| best-practices | 7 | examples | 13 |
| features | 12 | graph-nexus | 3 |
| installing | 10 | integrations | 6 |
| site | 1 | timeline-js | 24 |
| timeline-react | 21 | **Tổng** | **110** |

Thân ngắn nhất là `examples-teammessages` (105 ký tự), dài nhất là `graph-nexus-timeline-js-api` (41.246). Jaccard ≥ 0,5 trên tập shingle 5 từ cho **17 cặp** trên toàn corpus, trong đó **16 cặp khác section**. Wiki ánh xạ 16 slug trùng sang slug chuẩn. Symbol xuất hiện trên nhiều trang nhất là `Chart.load` (12), theo sau là `Chart.layout` (10) và `Chart.foreground` (8).

Các bản Timeline JS và React gần trùng có thể chiếm nhiều vị trí top-k. q09 cần ghép hành vi combo khi chuyển giữa hai chế độ. q11 cần giữ cả hai phát biểu về phụ thuộc PDF để nhận ra mâu thuẫn.

## 2. Chunking, BM25 và Flat RAG

| Câu | Trang chuẩn | Fixed top-6 | Heading top-6 |
|---|---|---:|---:|
| q01 | WebGL | 1/1 | 1/1 |
| q06 | Self Links, Graph Centrality | 2/2 | 2/2 |
| q07 | Graph Centrality | 1/1 | 1/1 |
| q09 | Map Mode, Combos | 1/2 | 1/2 |
| q11 | PDF Export, Security, Third-party Libraries | 2/3 | 3/3 |
| q18 | Deprecation Process, Upgrading | 1/2 | 1/2 |

Trên 23 câu có trang chuẩn, recall tăng từ 92,0% (499 chunk fixed) lên 93,5% (809 chunk heading). Chênh lệch đến từ q11. Ở q09, các đoạn Map Mode và API Index xếp trên trang Combos (hạng 22 fixed, 26 heading). Ở q18, các đoạn về deprecation của Timeline xếp trên trang Upgrading (hạng 14, 11). Breadcrumb `Title > H2 > H3` giữ từ khóa tiêu đề trong mỗi đoạn. Với API thật `GraphNexus.webGLSupport()`, tokenizer giữ tên đầy đủ và thêm `webglsupport`, `web`, `gl`, `support` để BM25 khớp các từ trong q01.

## 3. Agentic loop

| Câu | Bước | Hành động và lý do dừng |
|---|---:|---|
| q01 | 1 | `answer`. Judge thấy đủ bằng chứng WebGL. |
| q09, thử có kiểm soát | 2 | Ép bước đầu `follow_links(Map Mode)`, thêm 1 mục. Judge sau đó chọn `answer`. Lượt benchmark gốc trả lời ở bước 1. |
| q24 | 3 | `search → search → search`. Số mục mới là 1, 3, 0. Agent dừng vì hết bằng chứng mới và từ chối nêu giá license. |

Benchmark gốc dùng `answer` hoặc `search`. Tái lập phép thử q09 bằng `python -m tools.review_diagnostics --follow-links` với LLM đã cấu hình. Agentic trung bình **2,1 lượt gọi và 1.674 token vào**, flat **1,0 lượt và 1.005 token vào**. Cả hai đạt 96%.

## 4. Compiled wiki

> CONFLICT: PDF export requires no additional dependencies because the PDF writer is built into Nexus [graph-nexus-features-pdf-export] vs PDF export requires importing PDFKit and optionally SVG-to-PDFKit as third-party plugins [graph-nexus-about-security][graph-nexus-integrations-third-party-libraries].

PDF Export mục *Dependencies* ghi bộ ghi tích hợp sẵn. Security ghi cần import PDFKit, còn Third-party Libraries ghi PDFKit được dùng và SVG-to-PDFKit là tùy chọn. Lint giữ **2 dòng `CONFLICT:`**, PDFKit và Leaflet, sau khi loại hai dòng phủ định. Site nói Leaflet đi kèm gói và tự tải khi chuyển sang map mode, còn Security hướng dẫn import plugin. Lượt lập chỉ mục ban đầu tạo 22 chủ đề với **132 lượt gọi, 207.322 token vào, 54.026 token ra, 0,1694 USD**. [PDF Export](data/raw/graph-nexus-features-pdf-export.md) · [Security](data/raw/graph-nexus-about-security.md) · [Third-party Libraries](data/raw/graph-nexus-integrations-third-party-libraries.md) · [Site](data/raw/site.md)

## 5. Knowledge graph

**1.401 nút** gồm Feature 270, Symbol 266, Option 254, Value 200, Page 110, Method 89, Component 65, Library 55, Mode 37, Event 33, Section 11 và Object 11.

| Lớp cạnh | Tổng | Quan hệ và số lượng |
|---|---:|---|
| Deterministic | 1.242 | `IN_SECTION` 110, `NEXT` 95, `LINKS_TO` 347, `MENTIONS` 434, `MEMBER_OF` 256 |
| LLM | 977 | `REQUIRES` 195, `CONFIGURED_BY` 382, `DEFAULT_IS` 135, `ALTERNATIVE_TO` 47, `REPLACED_BY` 14, `INCOMPATIBLE_WITH` 20, `IGNORES` 48, `PART_OF` 136 |
| Derived | 1.839 | `MENTIONED_IN` 1.357, `RELATED` 482 |

Đếm 1.013 triple đề xuất từ 110 phản hồi trích xuất đã cache. Bộ lọc loại 30 quan hệ ngoài ontology (**2,96%**) và 6 bằng chứng không đạt (**0,59%**), giữ 977 triple. Có 13 triple được giữ sau khi chuẩn hóa kiểu thực thể về `Feature`.

- `centrality metrics → IGNORES → self links` trả lời trực tiếp phần ảnh hưởng của self-links trong q06.
- `3D View → INCOMPATIBLE_WITH → map mode` giải thích vì sao `view3d` bị bỏ qua trong q10.
- `Betweenness centrality → CONFIGURED_BY → directed:true` bổ sung chi tiết về hướng cạnh bị bỏ sót ở q07.

Triple `zoom('fit') → REQUIRES → 3D View` lọt qua bộ lọc. Trang nguồn nói `zoom('fit')` đổi pivot trong 3D và zoom vẫn hoạt động như 2D. `evidence_ok` kiểm tra chuỗi trích dẫn hoặc độ phủ từ, nên bằng chứng gần câu gốc vẫn qua dù quan hệ tiên quyết bị suy diễn. [3D View](data/raw/graph-nexus-features-3d-view.md)

## 6. GraphRAG

q11 dùng các seed thực thể PDF export, export, Nexus và ba seed trang Third-party Libraries, Security, Architecture. Flat top-6 theo thứ tự là **Third-party Libraries, Security, Architecture, Nexus Documentation, Chart Export, PDF Export**. GraphRAG mở rộng 2 hop đến **288 nút, 529 cạnh, 53 trang**. Nó đưa vào sáu đoạn từ **PDF Export, Security, Architecture, Timeline React Export, Timeline JS Export và Third-party Libraries**, cùng facts trích nguồn từ các trang khác.

Hai hệ thống đều truy xuất 3/3 trang chuẩn. Đoạn PDF Export được chọn là *Introduction*, nên câu phủ định phụ thuộc trong *Dependencies* vắng khỏi ngữ cảnh. Khi bỏ ngưỡng hub 40 trong một phép đo riêng, subgraph tăng lên **493 nút (+205), 1.001 cạnh (+472)**. Câu trả lời vẫn nêu PDFKit và nhận **0,5/1** ở cả hai cấu hình. Phép đo giữ ngưỡng 40 trong mã nguồn.

<details>
<summary>53 trang GraphRAG duyệt ở q11, theo section</summary>

| Section | Trang |
|---|---|
| about | Accessibility, Performance, Security |
| basics | Architecture, Chart Basics, Combos, Events Basics, Loading Data, Map Mode, Time Bar |
| best-practices | Cross-Origin Images (CORS), Image Formats, Obfuscation Requirements |
| features | 3D View, Chart Export, Fonts and Font Icons, Graph Engine, PDF Export, Right-to-Left Text, Time Zones |
| graph-nexus | Nexus Documentation, Nexus API Index, API Signatures |
| installing | Nexus and TypeScript, Importing Nexus, Installing Nexus, Upgrading, Using Nexus with plain JavaScript, Using Nexus with Rollup, Using Nexus with Webpack |
| integrations | Angular Reference, React Reference, Platforms and Dependencies, Vue Reference, WebGL |
| site | Map how data connects in any JavaScript app |
| timeline-js | Nexus Timeline API Reference, Timeline (Plain JS), Export, Getting Started, Nexus Integration, Scales, Timeline Essentials |
| timeline-react | Nexus Timeline API Reference (React), Timeline (React), Entities, Events, Export, Getting Started, Nexus Integration, Instance Methods, State Management, Timeline Essentials |

</details>

## 7. Benchmark

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| closed_book | 34% | 0% | 1.40 | 1.0 | 52 / 46 | 0.0001 | 0 |
| flat | 96% | 93% | 1.94 | 1.0 | 1005 / 96 | 0.0006 | 0 |
| agentic | 96% | 92% | 3.52 | 2.1 | 1674 / 128 | 0.0009 | 0 |
| wiki | 74% | 93% | 2.18 | 1.0 | 1749 / 94 | 0.0008 | 0 |
| graph | 94% | 98% | 2.20 | 1.0 | 2593 / 83 | 0.0012 | 0 |
| hybrid | 94% | 100% | 2.01 | 1.0 | 2627 / 89 | 0.0012 | 0 |

1. **Theo nhóm.** Flat, agentic và graph dẫn single-hop (100%). Flat, agentic và hybrid dẫn multi-hop (100%). Flat, agentic, graph và hybrid cùng đạt 100% ở cross-component và unanswerable. Năm hệ thống truy xuất đạt 75% ở aggregation. Wiki dẫn conflict (q11, 1 điểm), đạt 73% ở single-hop và 50% ở unanswerable. Wiki từ chối sai ở q09, q15, q20 và suy diễn hướng dẫn Svelte ở q25. Flat đạt 0,5 ở q11 và 100% ở multi-hop.
2. **Recall và độ đúng.** Flat, agentic, wiki, graph và hybrid đưa trung bình **3,48 / 2,84 / 10,12 / 13,80 / 14,16 trang** mỗi câu. Recall đo độ phủ ở ngân sách thực tế của từng pipeline. So sánh hiệu quả truy xuất cần cùng ngân sách trang hoặc token. Wiki có recall 93% và accuracy 74%. Hybrid lấy đủ trang ở q13 nhưng thiếu danh sách API đã bỏ. Cả năm hệ thống truy xuất đạt 0,5 ở q07 dù có trang Graph Centrality.
3. **Hòa vốn.** Với `N = C_index / (c_flat − c_hệ_thống)`, wiki có tử 0,1694 USD và mẫu 0,0006 − 0,0008. Graph có tử 0,1657 USD và mẫu 0,0006 − 0,0012. Hai mẫu âm, nên chi phí tích lũy của hai hệ thống luôn cao hơn flat theo đơn giá đã đo.
4. **Chấm tay 5 câu, đồng ý 4/5.** Điểm tay/judge: flat q01 **1/1** (đúng `GraphNexus.webGLSupport()`), flat q07 **0,5/0,5** (thiếu vai trò rõ ràng của betweenness), wiki q11 **0,5/1** (suy diễn hai mức xuất PDF), hybrid q13 **0,5/0,5** (thiếu API), wiki q20 **0/0** (từ chối dù có `GraphNexus.info()`). Judge cùng model có thể thiên vị cách diễn đạt hoặc phần lý giải dài như ở q11. Shortcut điểm tối đa chỉ áp dụng cho lời từ chối đứng riêng. Kiểm tra 150 lượt cũ cho thấy thay đổi này giữ nguyên điểm đã ghi.

**Bootstrap cặp.** Lấy mẫu lại 25 ID có hoàn lại 1.000 lần bằng `random.Random(17).choices`, nội suy tuyến tính các phân vị 2,5% và 97,5%. Hiệu flat − graph là **+2 điểm phần trăm**, CI 95% **[0, 6]**, chạm 0. Hiệu flat − wiki là **+22**, CI **[6, 40]**. Lệnh `python -m tools.review_diagnostics` đọc bảng điểm đã nộp. [Script tái lập](tools/review_diagnostics.py)

**Giới hạn.** Có 25 câu, một lần chạy, một câu conflict và cùng model sinh/chấm. Chi phí dùng giá niêm yết **0,40 USD vào / 1,60 USD ra mỗi triệu token** cho `gpt-4.1-mini`, tính theo tổng token trước chiết khấu cached input và loại chi phí judge. [Chi tiết benchmark](out/benchmark.md) · [Giá GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini)

## 8. Khuyến nghị

Với một bộ tài liệu SDK thật của công ty, tôi sẽ chọn flat RAG với heading chunk làm mặc định vì đạt 96%, độ trễ 1,94 giây và chi phí khoảng 0,0006 USD/câu. Tôi sẽ dùng bước tổng hợp kiểu wiki để rà các chủ đề có nhiều nguồn bất đồng, vì đây là hệ thống duy nhất nhận diện được mâu thuẫn PDF ở q11. Tôi sẽ đo thêm trên một tập câu xung đột lớn hơn và dùng người hoặc model khác để chấm trước khi mở rộng quy trình đó.
