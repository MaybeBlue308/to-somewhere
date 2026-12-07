# Company presentation rules (VSI) as applied to technical documents

Sources (internal Viettel documents; refer to them by number, never copy them into deliverables):

- **QĐ 408/QĐ-VSI-TH, 08/08/2026**, Giám đốc Trung tâm Bán dẫn Viettel: "Quy định về thể thức và kỹ
  thuật trình bày văn bản hành chính trong Trung tâm Bán dẫn Viettel" (VSI). It applies Quy định
  11095/QĐ-CNVTQĐ (27/12/2023) of Tập đoàn Công nghiệp - Viễn thông Quân đội, Nghị định 30/2020/NĐ-CP and
  Thông tư 68/2023/TT-BQP. It replaces the earlier VHT rule (QĐ 288/QĐ-VHT): the centre is no longer part
  of VHT.
- **Chỉ thị 7507/CT-CNVTQĐ, 06/07/2026**, Tập đoàn: Viettel-branded publications, products and
  deliverables (incl. user manuals and B2B deliverables) use only the licensed brand fonts FS Magistral,
  FS PFBeauSansPro and Roboto; independent brands may use free commercial fonts (Noto Sans, Roboto, Open
  Sans, Inter, Be Vietnam Pro). Deadline for switching: 30/9/2026.

QĐ 408 governs administrative documents. Technical documents (specs, designs, test documents) follow its
presentation technique (Điều 6, 12, 16) and its issuer block (Điều 8), and leave out the other
administrative elements. Everything below is implemented in `template.py` / `docx_build.py`; do not
override it per document.

## Applied

| Rule (article) | Engine behaviour |
|---|---|
| A4 portrait; landscape only for wide tables (Điều 6.3–6.4) | A4 portrait |
| Margins: top/bottom 20–25 mm, left 30–35 mm, right 15–20 mm (Điều 6.5) | 20 / 20 / 30 / 15 mm (text width 16.5 cm) |
| Unicode Times New Roman (TCVN 6909:2001), black (Điều 6.6) | All body text Times New Roman, black, headings included; code in Courier New |
| Body 14 pt, justified, first line indented 1 or 1.27 cm, ≥ 6 pt between paragraphs, single to 1.5 line spacing (Điều 12.2) | 14 pt, justified, 1.27 cm, 6 pt after, 1.15 lines |
| Tables and notes in technical documents | Tables: 12 pt, left aligned, 1.15 lines; notes: 14 pt, justified, 1.15 lines. These styles are applied consistently across documents. |
| Page number from 1, hidden on page 1, Arabic, 14 pt, upright, centred, 1 cm from the top edge (Điều 6.9) | Header: centred page number, 1 cm from the top; none on the cover |
| Issuer block: parent organisation in capitals 13 pt; issuing unit below it in capitals 13 pt bold, a solid line under it ½ of its length, single spacing (Điều 8.1–8.3) | Cover: `organization_parent` (13 pt caps) and `organization` (13 pt bold caps) with a centred rule half as long as the unit line |
| Headings: parts/sections from large to small in order (Điều 12.3–12.5) | Decimal numbering, each number followed by a dot: 1., 1.1., 1.1.1. (Điều 12.5; 14 pt bold; level 1 in capitals) |
| Plain Vietnamese, simple and clear wording; technical terms explained; abbreviations only for common words, defined at first use (Điều 12.2) | Glossary section generated from the terms each document uses; acronym and CALQUE lint |
| Appendices numbered with Roman numerals; "Phụ lục I" on its own line, title in capitals, bold, centred (Điều 16.1) | `appendix: true` on a level-1 section: new page, "Phụ lục I" + TITLE; sub-sections I.1 |
| Re-issued management documents name the previous authors in the change section (Điều 16.3) | Every `history` entry needs `author` (lint HISTORY) |
| Scope mark such as "LƯU HÀNH NỘI BỘ": capitals, Times New Roman 13 pt, bold, centred in a single-line rectangle (Điều 16.2c) | `classification`: framed mark on the cover, also in the identification table and the footer |
| Content ends with "./." (Điều 12.2) | Optional: `end_mark: true` in docs.config.yaml (this owner chose no end mark for technical documents) |
| Codes of procedures/guidelines: QT.VSI.ZZ.XX, GL(HD).VSI.ZZ.XX/kkk, PLmn/…, BMmn/… (Điều 9.3) | Optional `company_code` meta: "Mã hiệu" row on the cover |
| Brand fonts for Viettel-branded deliverables (Chỉ thị 7507) | Diagrams use Roboto. A customer-facing document (user manual, B2B deliverable) sets `font: Roboto` in docs.config.yaml so the body uses the brand font instead of Times New Roman |

## Not applied (and why)

- Quốc hiệu/Tiêu ngữ, số/ký hiệu văn bản, địa danh-ngày tháng, chữ ký/đóng dấu, nơi nhận (Điều 7, 9–15):
  administrative-document elements; for a technical document they come from the document-control
  page (approvals, distribution) and from Voffice when the document is formally issued.
- Separate page numbering per appendix (Điều 16.1đ): kept continuous so the TOC stays valid.
- Digital-signature blocks and copy marks (Điều 14, 17–18): added by Voffice at issue time.

## Project settings that express the company identity

```yaml
project:
  organization_parent: "Tập đoàn Công nghiệp - Viễn thông Quân đội"   # cover line 1, capitals
  organization: "Trung tâm Bán dẫn Viettel"                          # cover line 2, bold capitals, rule below
  classification: "LƯU HÀNH NỘI BỘ"
  footer_notice: "Tài liệu này thuộc sở hữu của Viettel. Việc phát tán, sử dụng trái phép bị nghiêm cấm"
font: ""            # "" = Times New Roman (QĐ 408); "Roboto" for customer-facing deliverables (Chỉ thị 7507)
end_mark: false
```
