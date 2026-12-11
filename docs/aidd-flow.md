# Quy trình AIDD với nxv-devkit

## Tóm tắt

AIDD (phát triển phần mềm có AI dẫn dắt) trong dự án này là chuỗi lệnh `/nxv:*`: làm rõ yêu cầu → spec → plan → build → test → review → ship. AI làm phần việc nằm giữa các bước; đến mỗi điểm dừng, một người đọc kết quả và nói "yes" thì mới đi tiếp. Hai luồng nhánh chạy song song với chuỗi chính: **bug do QA báo** (`bug-analyze` → `test` → `bug-report`) và **khách đổi yêu cầu** (`cr`). Mọi tài liệu sinh ra nằm trong `docs/` của dự án: brief ở `docs/requirements/`, spec ở `docs/specs/`, plan ở `docs/plans/`.

## 1. Luồng tổng quát

```mermaid
flowchart TD
  A["Yêu cầu khách còn mơ hồ"] --> B["/nxv:discover<br/>brief"]
  B --> C["/nxv:spec<br/>spec"]
  C --> D["/nxv:plan<br/>plan"]
  D --> E["/nxv:build<br/>code + test, mỗi task một commit"]
  E --> F["/nxv:test after-build<br/>review, verify, mở PR"]
  F -.->|"trước khi lên production"| G["/nxv:ship<br/>GO / NO-GO"]
  Q["QA báo bug"] --> H["/nxv:bug-analyze<br/>phân tích, chưa sửa"]
  H --> I["/nxv:test<br/>test đỏ, sửa, test xanh, mở PR"]
  I --> J["/nxv:bug-report<br/>báo cáo cho QA"]
  R["Khách đổi yêu cầu"] --> K["/nxv:cr<br/>phân tích, chưa viết code"]
  K -->|"nhỏ"| I2["/nxv:test"]
  K -->|"lớn"| D
```

| Bước | Lệnh | Cần | Ra | Ai duyệt |
|------|------|-----|----|----------|
| Làm rõ yêu cầu | `/nxv:discover` | Yêu cầu của khách: văn bản dán vào, RFP, email, ghi chú họp | Brief (kèm câu hỏi cho khách) | Người chạy lệnh, bằng một "yes" rõ ràng trước khi ghi file brief |
| Viết spec | `/nxv:spec` | Brief (nếu có) hoặc mô tả tính năng | Spec | Người chạy lệnh xác nhận trước khi sang bước sau |
| Chia việc | `/nxv:plan` | Spec | Plan: task nhỏ, có tiêu chí nghiệm thu, có thứ tự phụ thuộc | Người chạy lệnh đọc plan (bước này chỉ đọc, không đụng code) |
| Làm | `/nxv:build` (một task) hoặc `/nxv:build auto` (cả plan) | Spec và plan | Code, test, mỗi task một commit | Với `auto`: một lần duyệt plan, sau đó chỉ dừng khi gặp sự cố (xem mục 4) |
| Kiểm và mở PR | `/nxv:test after-build` | Các commit do `build` tạo | Review, ảnh kiểm thử trên Playwright / Simulator, PR | Người chạy lệnh trả lời hai câu hỏi: kiểm thử ở đâu, có mở PR không |
| Review riêng | `/nxv:review` | Thay đổi đã stage hoặc commit gần đây | Báo cáo review: Critical, Required, Optional, Nit | Người chạy lệnh quyết định sửa gì |
| Chốt trước khi lên production | `/nxv:ship` | Thay đổi hiện tại | Quyết định GO hoặc NO-GO kèm kế hoạch rollback | Người chạy lệnh; có lỗi Critical thì mặc định là NO-GO, trừ khi người chạy lệnh chấp nhận rủi ro |
| Phân tích bug | `/nxv:bug-analyze` | Ticket bug của QA | Phân tích gồm phạm vi, đối chiếu spec, nguyên nhân hoặc giả thuyết, đề xuất sửa | Người chạy lệnh ký từng điểm trong danh sách đánh số |
| Sửa bug | `/nxv:test` | Kết luận từ `bug-analyze` | Test tái hiện bug (đỏ), bản sửa, test xanh, PR | Người chạy lệnh xác nhận: kiểm thử ở đâu, có mở PR không |
| Báo cáo cho QA | `/nxv:bug-report` | PR hoặc ticket đã sửa | Báo cáo bốn mục: Cause, Solution, Impact range, PR; đăng lên ticket | Người chạy lệnh xác nhận trước khi đăng |
| Yêu cầu đổi | `/nxv:cr` | Nội dung CR | Bảng "trước và sau" trên spec, phạm vi ảnh hưởng, cỡ nhỏ hoặc lớn | Người chạy lệnh ký; sau đó mới sửa spec và ghi một dòng vào `Change History` |

Các lệnh còn lại (`code-simplify`, `webperf`, `handoff`, `retro`) và các skill release, e2e: xem [README](../README.md).

## 2. Tình huống nào, gõ lệnh nào

| Tình huống | Gõ | Vì sao không phải lệnh khác |
|------------|-----|------------------------------|
| Khách gửi một yêu cầu còn mơ hồ, chưa rõ mục tiêu, người dùng, phạm vi | `/nxv:discover` | `spec` chỉ dùng khi đã biết mục tiêu và người dùng |
| Đã biết cần làm gì, chưa có spec | `/nxv:spec` | |
| Đã có spec, chưa có danh sách task | `/nxv:plan` | |
| Đã có plan, bắt đầu làm | `/nxv:build` hoặc `/nxv:build auto` | `build auto` bắt buộc đã có spec; chưa có thì dừng và bảo chạy `/nxv:spec` |
| Làm xong, cần kiểm và mở PR | `/nxv:test after-build` | Không dùng `/nxv:test` trơn, vì sẽ viết lại test từ đầu |
| QA báo một lỗi | `/nxv:bug-analyze` | Chưa sửa ngay; phải biết lỗi nằm ở đâu và QA có đọc sai spec không |
| Spec đã nói rõ hành vi mới mà code chưa làm | `/nxv:bug-analyze` | Đây là bug, không phải CR |
| Spec chưa nói, hoặc nói khác hành vi khách đang đòi | `/nxv:cr` | Đây là CR: chính spec phải đổi |
| CR mà chưa có spec | `/nxv:spec` hoặc `/nxv:discover update` | `cr` dừng lại và chỉ sang hai lệnh này |
| Sửa xong bug, cần báo cho QA | `/nxv:bug-report` | |
| Sắp đưa thay đổi lên production | `/nxv:ship` | |

## 3. Việc của từng vai

Kit chỉ gán đúng một vai cố định: **người ký khi cần lệch khỏi spec** (`spec.owner_role`, mặc định là "spec owner"). Các vai dưới đây chỉ ghi điều các lệnh thực sự đòi hỏi hoặc tạo ra.

**Dev**
- Chạy chuỗi `spec` → `plan` → `build` → `test after-build`, và `bug-analyze` → `test` khi có bug.
- Trả lời các điểm dừng: duyệt plan, chọn nơi kiểm thử, quyết định mở PR.
- Khi sửa phải lệch spec: dừng lại, ghi "CR owed" và chuyển cho người ký spec.

**QA**
- Khi báo bug, cung cấp đủ sáu thông tin: ticket, màn hình hoặc tính năng, các bước tái hiện, kết quả thấy, kết quả mong đợi, môi trường (thiết bị, hệ điều hành, trình duyệt, kích thước màn hình). Thiếu trường nào là `bug-analyze` hỏi lại, không tự suy ra.
- Đọc báo cáo sửa lỗi trên ticket và retest đúng các điểm trong mục "Impact range". Điểm nào ghi "(needs QA confirm)" là chỗ AI chưa chắc.
- Phần kiểm thử trên thiết bị thật (ví dụ iOS, Android, WebView) do con người làm; kit không ghi "đã test OK" cho thứ nó chưa chạy.

**BA / PM**
- Brief do `discover` tạo có sẵn danh sách câu hỏi cho khách. Khi khách trả lời, đưa câu trả lời vào bằng `/nxv:discover update`.
- Người ký spec (`spec.owner_role`) quyết định khi một bản sửa phải lệch spec; sau khi xác nhận, `/nxv:cr` ghi thay đổi vào spec.
- Với một CR, người đọc bản phân tích của `cr` thấy: câu nào của spec đổi, code, test và dữ liệu nào bị ảnh hưởng, cỡ nhỏ hay lớn. Kit không ước lượng giờ công; việc đó do con người quyết.

## 4. AI dừng ở đâu, và không bao giờ tự làm gì

AI dừng chờ người ở các điểm sau:
- `discover`: trước khi ghi file brief cuối cùng, cần một "yes" rõ ràng.
- `spec`: trước khi sang bước tiếp theo.
- `plan`: để người đọc plan. Nếu file plan đã có task chưa xong cho việc khác, AI hỏi trước khi ghi, không ghi đè.
- `build auto`: một lần duyệt plan; câu trả lời lấp lửng như "chắc ổn" hay "I guess" không tính là duyệt. Sau đó AI chỉ dừng khi test không qua được, spec mơ hồ, hoặc task rủi ro cao: đổi quyền hoặc xác thực, migration xóa dữ liệu, thanh toán, deploy, đụng secret, hay bất cứ thứ gì không `git revert` được.
- `bug-analyze` và `cr`: kết thúc bằng danh sách đánh số các điểm cần ký, mỗi điểm có đáp án AI đề xuất; trả lời "yes" là chấp nhận.
- `test`: hỏi trước khi kiểm thử trên Playwright / Simulator và hỏi trước khi mở PR. Ba giả thuyết bị loại mà bug vẫn chưa rõ thì dừng, không sửa mò.
- `bug-report`: hỏi trước khi đăng lên ticket.

AI không bao giờ tự làm:
- Viết hay sửa code trong `bug-analyze` và `cr`.
- Đổi spec trước khi người xác nhận (`cr` chỉ sửa spec sau yes, và không commit ngay: thay đổi đi cùng PR với code).
- Mở PR mà chưa hỏi, hoặc đổi trạng thái ticket, người được giao hay trường nào khác (chỉ thêm ghi chú).
- Ghi "đã test OK" cho một kiểm tra không chạy: thiếu công cụ hay không khởi động được thì ghi "chưa kiểm thử".
- Gọi `/nxv:plan` thay người dùng sau một CR lớn: lệnh đó chỉ người dùng tự gõ.

## 5. Một vòng minh họa: sửa một bug

Ví dụ minh họa với giá trị bịa, không phải dữ liệu của dự án.

1. QA tạo ticket `#123`: ở màn hình "Hồ sơ", nhập tên trùng rồi bấm Lưu ngay vẫn lưu được. Mong đợi: báo trùng tên.
2. Dev gõ `/nxv:bug-analyze #123`. AI đọc ticket, dẫn đúng dòng spec ("tên không được trùng"), chỉ ra chỗ kiểm tra trùng chỉ chạy khi rời ô nhập, rồi đề xuất sửa. AI dừng, liệt kê 2 điểm cần ký.
3. Dev trả lời "yes". AI hỏi "Chạy `/nxv:test` để sửa luôn?"; Dev chọn chạy.
4. `/nxv:test`: viết test tái hiện bug (đỏ), sửa, test xanh, chạy toàn bộ test, xem có cần review không, hỏi kiểm thử trên Playwright, hỏi có mở PR không.
5. Sau khi PR mở, `/nxv:bug-report` soạn báo cáo bốn mục, Dev duyệt, báo cáo lên ticket `#123`.
6. QA đọc mục "Impact range", retest màn hình "Hồ sơ" và các màn hình dùng chung ô nhập tên.

## 6. Cấu hình của dự án

Repo này chưa có `.claude/nxv-devkit.yml` nên mọi giá trị là mặc định của kit.

| Thiết lập | Giá trị (mặc định) |
|-----------|--------------------|
| `language` | ngôn ngữ của người chạy lệnh |
| Nơi lưu brief (`requirements.path`) | `docs/requirements/{slug}/brief.md` |
| Nơi lưu spec (`spec.path`) | `docs/specs/{slug}/spec.md` |
| Nơi lưu plan (`plan.path`) | `docs/plans/{slug}/plan.md` |
| Nhánh so sánh (`base_branch`) | `origin/HEAD`, rồi `main`, rồi `develop` |
| Tracker (`trackers.default`) | `github` |
| Người ký khi lệch spec (`spec.owner_role`) | `spec owner` |
| Cách mở PR (`pr.skill`) | không đặt: `/nxv:test` dùng `gh pr create` |
| `layers` | chưa khai báo: mọi thư mục dùng chung một luồng |

Muốn đổi, copy `templates/nxv-devkit.example.yml` thành `.claude/nxv-devkit.yml` trong dự án và sửa; chi tiết từng khóa ở `references/config-schema.md` của kit.

---

Dựa trên nxv-devkit 0.4.0, 2026-12-11. Sau khi cập nhật kit, tạo lại bằng `/nxv:aidd-doc --force` (lệnh này ghi đè các chỗ đã sửa tay).
