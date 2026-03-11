# Azure Blob Storage CLI Tool

Công cụ dòng lệnh Python tương tác để **Upload** và **Download** dữ liệu lên/từ Azure Blob Storage.

---

## Yêu cầu

- Python 3.8+
- Azure Storage Account và Connection String

---

## Cài đặt

**1. Cài thư viện**
```bash
pip install -r requirements.txt
```

**2. Cấu hình `.env`**

Copy file `.env.example` thành `.env`, sau đó điền Connection String của Azure vào:
```env
AZURE_CONNECTION_STRING="DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net"
```

> **Lấy Connection String ở đâu?**  
> Azure Portal → Storage Account → **Security + Networking** → **Access keys** → Copy `Connection string`

---

## Sử dụng

### Download
```bash
python main.py download
```

**Các bước:**
1. Chọn **Container** từ danh sách (gõ số tương ứng).
2. Duyệt thư mục/file trong Container:
   - Gõ **số** để đi vào thư mục hoặc chọn file.
   - Gõ **nhiều số cách nhau bằng dấu cách** để tải nhiều file cùng lúc (ví dụ: `2 4 5`).
   - Chọn `[Download All in this folder]` để tải toàn bộ thư mục hiện tại.
   - Chọn `[Go Up One Level]` hoặc gõ `q` để quay lui.
3. Nhập thư mục lưu trên máy (hoặc Enter để lưu vào thư mục hiện tại).
4. Download hoàn tất → Tool tự đóng.

---

### Upload
```bash
python main.py upload
```

**Các bước:**
1. Chọn **Container** từ danh sách (hoặc tạo Container mới).
2. Nhập **đường dẫn** đến file hoặc thư mục trên máy cần upload.
   - Có thể là file đơn lẻ: `C:\data\invoice.pdf`
   - Hoặc cả thư mục: `C:\data\invoices\` (Tool sẽ upload toàn bộ cây thư mục và giữ nguyên cấu trúc)
3. Nhập **thư mục đích** trên Azure (để trống → lưu ở root của Container).
4. Upload hoàn tất → Tool tự đóng.

---

## Ghi chú

| Phím | Tác dụng |
|------|----------|
| `q`  | Quay lại màn hình trước / Thoát ở menu Container |
| `Enter` | Chọn giá trị mặc định |
| `1 3 5` | Chọn nhiều file cùng lúc khi Download |

- Nếu nhập tên thư mục lưu chưa tồn tại trên máy, Tool sẽ **tự động tạo thư mục** đó.
- Container mới tạo xong có thể mất vài giây để xuất hiện trong danh sách.
- Container bị xóa cần chờ Azure dọn dẹp (thường vài phút) trước khi tạo lại cùng tên.

---

## Cấu trúc thư mục

```
up_down_data/
├── main.py              # File chạy chính
├── requirements.txt     # Danh sách thư viện cần cài
├── .env                 # Cấu hình kết nối Azure (KHÔNG commit lên Git)
├── .env.example         # File mẫu cấu hình
└── src/
    └── azure_client.py  # Lớp kết nối Azure Blob Storage
```
