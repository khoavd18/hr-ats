# LLM contract: hr-ats

Mọi giá trị UNKNOWN phải được người phụ trách chốt; không tự điền.

| Mục | Giá trị |
|---|---|
| Nhà cung cấp LLM được duyệt | UNKNOWN (ứng viên: Anthropic Claude, OpenAI) |
| Model id cố định | UNKNOWN |
| Dữ liệu được gửi cho LLM | Text CV đã che tên, ảnh, giới tính, tuổi, địa chỉ; JD của Job; riêng báo cáo T45 chỉ bảy tổng số theo spec 11 |
| Dữ liệu không được gửi | Ảnh chân dung, CCCD/hộ chiếu, số tài khoản, thông tin sức khoẻ |
| Model embedding | UNKNOWN (cần hỗ trợ tiếng Việt + tiếng Anh) |
| Phiên bản prompt | Lưu trong `src/ai/hr_ats_ai/prompt_templates/`, mỗi lần đổi tăng version |

## Ranh giới dữ liệu CV sau AppSec Phase 2

VERIFIED: parse, embedding và scoring đều gọi `prepare_cv_for_ai` trước khi
truyền nội dung tới adapter. Họ tên/địa điểm có nhãn được đọc tại local; dữ liệu
danh tính do provider trả không được dùng thay thế. Scoring kiểm lại cả nội dung
đã lưu từ phiên bản cũ. Che cả tên không gắn nhãn sau tiêu đề CV trước phần
chuyên môn, cùng các nhãn địa điểm Việt/Anh (`Địa chỉ`, `Địa điểm`, `Location`,
`City`). Khi nhận diện nhãn CCCD/hộ chiếu/tài khoản/sức khỏe,
chuỗi số định danh dài hoặc một số cách tự khai bệnh sử, dừng trước adapter và
yêu cầu HR kiểm tra/ẩn danh; không gửi phần còn lại của tài liệu để thử đoán.

Bộ nhận diện dùng quy tắc VI/EN (T49 bổ sung thêm nhãn CV Việt Nam như quốc tịch,
quê quán, dân tộc, tôn giáo, người tham chiếu, mạng xã hội/website, dòng có icon đầu dòng
thường gặp ở TopCV/Canva, tiền tố tiêu đề `CV -`/`TopCV -` và chặn đóng sớm đối với
nhãn `MST`/`mã số thuế`/`BHXH`/`BHYT`), nhưng vẫn không phải NER hay chứng nhận loại bỏ
mọi PII trong văn bản tùy ý. Nhà cung cấp, model và chính sách dữ liệu thật vẫn phải được
phê duyệt như bảng trên. Không đổi nội dung prompt hoặc phiên bản prompt ở lượt sửa này.

## Các tác vụ LLM
1. **Parse CV** → JSON theo schema cố định (thông tin liên hệ, học vấn, kinh nghiệm, kỹ năng, ngôn ngữ, số năm KN). Tách thành nhiều prompt nhỏ theo nhóm thông tin.
2. **Chấm điểm CV theo Job** → mức Cao / Trung bình / Thấp + điểm 0–100, đạt/không từng tiêu chí bắt buộc, 2–3 lý do, cờ cảnh báo.
3. **Nhận xét báo cáo (T45)** → chọn/sắp xếp câu trung tính từ tập cố định,
   kiểm khớp các tổng số `new_cvs`, `screened`, `submitted`, `interviews`,
   `offers`, `placements`, `overdue_jobs`. Chỉ nhận số nguyên không âm; không
   nhận tên, Job, CV, liên hệ hoặc nhận xét tự do của HR làm đầu vào AI. Kết quả
   lưu model/prompt version và bản gốc; KPI vẫn `definition_status: draft`.

VERIFIED: prompt `report_narrative/v1`, schema đầu ra và grounding được kiểm
bằng `tests/unit/test_report_narrative.py`. AI không tạo số mới hoặc ngưỡng
hiệu suất. HR có thể sửa nhận xét tối đa 2000 ký tự qua guard quy tắc, sau đó
xem trước và bấm duyệt đúng revision mới gửi. Guard không chứng minh loại mọi
PII trong văn bản tùy ý. Không tự gửi báo cáo từ output AI. Provider thật và
chính sách dữ liệu tiếp tục cần được duyệt như bảng trên; test dùng FakeLLM.

## Bộ đánh giá
- 100–200 CV cũ đã ẩn danh, có kết quả tuyển dụng thật và đánh giá của recruiter.
- Chỉ số: độ chính xác trích xuất theo trường; tỉ lệ ứng viên tốt nằm trong top 10 (precision@10); mức đồng thuận AI–recruiter.
- Kiểm tra thiên lệch: chấm lại cùng CV khi đổi tên/giới tính; chạy lại mỗi khi đổi model hoặc prompt.

## Tiêu chí chấp nhận trước khi bật cho cả team
UNKNOWN: ngưỡng đồng thuận AI–recruiter do team chốt.

## Lệnh chạy eval harness (T31)

Chạy trong `src/backend/` sau khi cài dependency bằng `uv sync`.

```bash
# Parse accuracy (offline, không cần mạng)
uv run python -m hr_ats_ai.eval.run_parse_eval --provider fake --data synthetic

# Score accuracy (offline)
uv run python -m hr_ats_ai.eval.run_score_eval --provider fake --data synthetic

# Bias check (offline)
uv run python -m hr_ats_ai.eval.run_bias_check --provider fake --data synthetic

# Tải dataset công khai (cần kaggle.json + internet)
uv run python -m hr_ats_ai.eval.download_datasets

# Với provider thật (cần API key dành cho provider đó)
uv run python -m hr_ats_ai.eval.run_score_eval --provider anthropic --model claude-opus-5-5 --data synthetic
```

Báo cáo sinh ra tại `src/ai/var/reports/<ngày>-<loại>-<model>-v<version>.md`.
Chạy trong CI trước mỗi lần deploy với `--provider fake --data synthetic`.

## So sánh đa mô hình & tập phản hồi HR đã ẩn danh (T55)

1. **Xuất tập phản hồi HR đã ẩn danh (chỉ chạy CLI quản trị, lưu ngoài Git tại `src/ai/var/golden/`):**
   - Chỉ lấy hồ sơ đang hoạt động, **bắt buộc có `consent_at`**, có phản hồi `AiFeedback` đồng thuận không mâu thuẫn, chạy lại chốt chặn `prepare_cv_for_ai` (fail-closed với CCCD/MST/BHXH/sức khoẻ/ngân hàng), che email/SĐT trong JD, ẩn danh mã bằng HMAC (`case_*`, `job_*`), loại bỏ mọi comment tự do / lý do từ chối tự do / danh tính, và tự tách xác định thành `golden-eval.jsonl` (80%) + `golden-holdout.jsonl` (20%).
   - Vẫn cần đối xử như dữ liệu sản phẩm nhạy cảm theo Luật 91/2025/QH15 & NĐ 356/2025/NĐ-CP; tuyệt đối không commit vào Git và không đưa mẫu trong tập `holdout` vào prompt.

```bash
# Xuất tập golden từ phản hồi HR đã có đồng ý (chạy trong src/backend/)
uv run python -m app.scripts.export_golden_dataset --out-dir ../ai/var/golden --min-votes 1 --holdout-ratio 0.2

# Chấm 1 mô hình trên tập golden JSONL
uv run python -m hr_ats_ai.eval.run_score_eval --provider fake --data golden:../ai/var/golden/golden-eval.jsonl

# So sánh nhiều mô hình (OpenAI / Anthropic / Ollama local) kèm độ trễ P95, chi phí USD/CV & thắng/thua theo cặp
uv run python -m hr_ats_ai.eval.run_compare_eval \
  --spec openai/gpt-4o-mini@v1 \
  --spec anthropic/claude-sonnet-4-5@v1 \
  --spec ollama/qwen2.5:7b@v1 \
  --pricing openai/gpt-4o-mini=0.15,0.60 \
  --pricing anthropic/claude-sonnet-4-5=3.0,15.0 \
  --data golden:../ai/var/golden/golden-eval.jsonl \
  --repeats 1

# Cổng chống hồi quy tuỳ chọn so với báo cáo JSON mốc (ngưỡng giảm do team quyết định, không tự bịa mặc định)
uv run python -m hr_ats_ai.eval.run_compare_eval \
  --spec fake --data synthetic --limit 10 \
  --baseline ../ai/var/reports/<ngay>-compare-synthetic.json \
  --max-kappa-drop 0.05
```

Báo cáo so sánh sinh ra đồng thời dạng `.md` và `.json` trong `src/ai/var/reports/`. Ngưỡng chấp nhận chính thức vẫn giữ `UNKNOWN` cho đến khi team HR & kỹ thuật phê duyệt.
