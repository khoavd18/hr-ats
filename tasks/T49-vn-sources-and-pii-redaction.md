# T49 · Nhận diện kênh email tuyển dụng Việt Nam và tăng cường ẩn danh CV

**Phụ thuộc:** T11, T24, T26, T29.  
**Nhóm:** Đợt C · Tối ưu cho thị trường tuyển dụng Việt Nam (phần lõi không bị chặn bởi pháp chế/OAuth).

## Mục tiêu
1. Phân loại tự động nguồn email CV đến trong IMAP (`topcv`, `vietnamworks`, `linkedin`, `itviec`, `careerviet`, `glints`, `direct_email`) chặt theo tên miền khớp chính xác hoặc subdomain (chống giả mạo chuỗi con).
2. Làm sạch tiền tố chuyển tiếp/trả lời (`Re:`, `Fwd:`, `FW:`, `Tr:`, `Chuyển tiếp:`) và thẻ sàn (`[TopCV]`, `[VietnamWorks]`, `[ITviec]`, `[CareerViet]`, `[CareerBuilder]`, `[LinkedIn]`, `[Glints]`) khi khớp tiêu đề Job trong `match_job()`, giữ nguyên ưu tiên tuyệt đối cho mã `[JOB-XXXXXXXX]` và quy tắc chỉ khớp một Job `open` duy nhất.
3. Chặn gửi thư xác nhận tự động (`cv_received`) tới địa chỉ nhận dạng `noreply`/`no-reply`/`do-not-reply`/`notifications`/`mailer-daemon`/`bounce`/`postmaster`.
4. Cung cấp báo cáo nháp toàn hộp thư `GET /api/v1/reports/sources?from=&to=` (chỉ `admin`/`lead`, `Cache-Control: no-store`, từ chối 422 nếu truyền filter không áp dụng) và thẻ tải lười `InboundSourcesCard` trên màn hình Báo cáo.
5. Tăng cường quy tắc ẩn danh tất định VI/EN trong `src/ai/hr_ats_ai/anonymize.py` cho bố cục TopCV/Canva/VietnamWorks (nhãn quốc tịch, quê quán, dân tộc, tôn giáo, chiều cao/cân nặng, người tham chiếu, mạng xã hội/portfolio/website, dòng có icon đầu dòng, tiền tố tiêu đề `CV -`/`TopCV -`, mở rộng tiêu đề phần chuyên môn và chặn đóng sớm `CVPrivacyError` với nhãn `MST`/`mã số thuế`/`BHXH`/`BHYT`).

## Ngoài phạm vi
- Tích hợp Zalo OA/ZNS, Gmail OAuth hoặc Microsoft 365 Graph OAuth (cần chốt nhà cung cấp và credential riêng).
- T42 (form công khai W6, cần duyệt pháp chế) và T43 (đăng tin W7, cần duyệt kênh).
- Thay đổi mô hình LLM, nội dung prompt hay thay thế bộ quy tắc bằng NER bên thứ ba.

## Tiêu chí nghiệm thu
- Migration additive `0021_inbound_channel` upgrade/downgrade/upgrade sạch và khớp `Base.metadata`.
- Test unit kiểm chứng phân loại tên miền/chống spoof, phát hiện `noreply`, làm sạch subject, che PII mở rộng/icon, chặn đóng sớm `MST`/`BHXH`/`BHYT` mà không chặn nhầm ngữ cảnh nghề nghiệp kế toán/C&B, và giữ nguyên 50/50 CV tổng hợp T06.
- Test tích hợp kiểm chứng lưu `channel`, khớp Job sau khi bỏ tiền tố, giữ cột `channel` khi purge T29, chặn `queue_receipt` với địa chỉ `noreply`, báo cáo `/reports/sources` đúng quyền (`admin`/`lead` 200, `recruiter` 403, extra filter 422) và ma trận phân quyền OpenAPI phủ đủ.
- UI tiếng Việt hoàn toàn qua `src/frontend/src/i18n/vi.ts`, chỉ hiện cho `admin`/`lead`, tải lười khi bấm mở.
