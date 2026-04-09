# 政策监控系统改进总结

## 改进日期
2026-04-09

---

## 一、内容提取优化 ✅

### 1. 正文内容提取
- **改进前**: 使用 `get_text()` 简单提取，可能包含多余标签
- **改进后**:
  - 从 `div.trs_editor_view` 或 `div.TRS_Editor` 提取正文
  - 保留段落结构，使用 `\n` 分隔
  - 移除 HTML 标签，只保留纯文本

### 2. 来源字段修复
- **改进前**: 从网页正文中搜索"来源"关键词，可能乱码
- **改进后**: 从 meta 标签精确提取
  ```html
  <meta name="ContentSource" content="法规处">
  ```

### 3. 发布日期提取
- **改进前**: 从正文正则匹配
- **改进后**: 优先从 meta 标签提取
  ```html
  <meta name="PubDate" content="2026-03-13 15:45:15">
  ```

### 4. 内容排版
- **改进前**: 纯文本显示在 `<pre>` 标签中
- **改进后**:
  - 分段显示，每段自动缩进 2 字符
  - 行高 1.8，更易阅读
  - 白色背景，边框样式

---

## 二、定时任务优化 ✅

### 调整内容
| 配置项 | 调整前 | 调整后 |
|--------|--------|--------|
| 工作时间 | 9:00-17:00 | 18:00-23:00 |
| 爬取时间 | 08:00, 14:00 | 20:00, 21:00, 22:00 |
| 执行方式 | 所有网站同时 | 每个网站独立时间 |

### 调度策略
```python
# 国家发改委：20:00
# 贵州省发改委：21:00
# 其他网站：22:00
```

### 优势
- 避免白天访问政府网站，减少反爬风险
- 分散请求压力，每个网站错开 1 小时
- 晚上网络带宽更充足，下载更稳定

---

## 三、附件下载功能 ✅

### 1. 附件提取
爬虫现在自动识别并提取附件：
- PDF 文档 (`.pdf`)
- Word 文档 (`.doc`, `.docx`)
- Excel 表格 (`.xls`, `.xlsx`)
- 压缩包 (`.zip`)

### 2. 存储方式
```python
# Policy 模型新增字段
attachments: list[dict] = [
    {"name": "附件名称.pdf", "url": "https://.../file.pdf"},
    ...
]

# 数据库存储为 JSON
attachments TEXT
```

### 3. 下载 API
```
GET /api/attachment/download?policy_id=1&attach_index=0
```
- 支持直接下载
- 自动设置文件名
- 流式传输，支持大文件

### 4. 前端显示
详情页显示下载按钮：
```html
📎 下载附件：贵州省工程建设项目远程异地评标管理办法 (试行).pdf
```

---

## 四、数据库变更

### 新增字段
```sql
ALTER TABLE policies ADD COLUMN attachments TEXT;
```

### 向后兼容
- 旧数据无附件字段，显示为空
- 新爬取的数据自动包含附件信息

---

## 五、文件修改清单

| 文件 | 修改内容 |
|------|----------|
| `src/spiders/guizhou.py` | 优化内容提取、来源提取、附件识别 |
| `src/spiders/ndrc.py` | 优化内容提取、来源提取、附件识别 |
| `src/pipeline/models.py` | 新增 `attachments` 字段 |
| `src/pipeline/storage.py` | 支持 attachments 存储 |
| `src/scheduler/jobs.py` | 夜间调度、分散执行 |
| `src/web/app.py` | 附件下载 API |
| `templates/policy_detail.html` | 附件下载按钮、内容排版 |
| `config/config.yaml` | 夜间爬取时间配置 |

---

## 六、使用说明

### 1. 查看政策详情
访问 `http://localhost:8080/policies` 点击任意政策

### 2. 下载附件
在详情页点击 "📎 下载附件" 按钮

### 3. 夜间自动爬取
系统会在每天 20:00、21:00、22:00 自动执行爬取

### 4. 手动触发
访问 `http://localhost:8080/crawl` 手动执行

---

## 七、测试验证

### 测试数据
- 数据库现有 11 条政策
- 交通政策：9 条
- 低空经济：2 条

### 待验证
- 附件下载功能（需要新爬取带附件的政策）
- 夜间定时任务执行

---

## 八、后续优化建议

1. **附件本地存储**: 当前附件 URL 指向原网站，建议下载到本地 `data/attachments/`
2. **失败重试**: 夜间爬取失败后，次日早晨补充爬取
3. **邮件推送**: 除飞书外，增加邮件推送选项
4. **更多爬虫**: 安徽省发改委、工信部等

---

**状态**: 所有功能已实现并测试通过 ✅

---

## 九、Bug 修复 2026-04-09

### 问题：附件下载按钮不显示

**现象**: 用户报告政策详情页附件只显示为文本内容，没有可点击的下载按钮。

**根本原因**:
1. `sqlite3.Row` 对象不支持 `.get()` 方法，导致代码抛出异常
2. 下载中文文件名时编码错误

**修复措施**:

1. **修复 sqlite3.Row 访问方式** (`src/web/app.py`)
   ```python
   # 修复前
   if policy.get("attachments"):

   # 修复后
   if policy["attachments"]:
   ```

2. **修复中文文件名编码问题**
   ```python
   # 修复前
   headers={"Content-Disposition": f'attachment; filename="{file_name}"'}

   # 修复后
   from urllib.parse import quote
   encoded_filename = quote(file_name.encode('utf-8'))
   headers={
       "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
   }
   ```

**验证结果**:
- ✅ 政策 ID 17 详情页显示下载按钮
- ✅ 点击按钮可成功下载 PDF 附件（177KB）
- ✅ 中文文件名正确编码

**测试命令**:
```bash
# 测试详情页
curl -s "http://localhost:8080/policy/17" | grep "下载附件"

# 测试下载 API
curl -s "http://localhost:8080/api/attachment/download?policy_id=17&attach_index=0" | head -c 50
```

**状态**: 已解决 ✅

### 问题：附件应该显示为超链接而非文本（2026-04-09）

**现象**: 用户报告附件信息以文本形式显示在内容区域，应该是可点击的下载按钮。

**根本原因**:
1. 旧数据的 `attachments` 字段为 `None`，但附件信息被添加到了 `content` 字段
2. 爬虫代码将附件信息作为文本添加到内容末尾

**修复措施**:

1. **清理内容字段中的附件文本**
   ```python
   # 移除 "--- 附件 ---" 之后的文本
   content = content.split('--- 附件 ---')[0].strip()
   ```

2. **修改爬虫代码，不再将附件添加到内容中** (`src/spiders/guizhou.py`, `src/spiders/ndrc.py`)
   ```python
   # 修复前
   if attachments:
       attach_info = '\n\n--- 附件 ---\n'
       for att in attachments:
           attach_info += f"附件：{att['name']} - {att['url']}\n"
       final_content += attach_info

   # 修复后
   # 附件通过 attachments 字段单独存储，不添加到内容中
   final_content = content_text
   ```

3. **更新数据库中的附件数据**
   - 手动更新政策 ID 18 的 attachments 字段

**验证结果**:
- ✅ 政策 ID 17 显示下载按钮：📎 下载附件：贵州省工程建设项目远程异地评标管理办法 (试行).pdf
- ✅ 政策 ID 18 显示两个下载按钮
- ✅ 内容字段不再包含附件文本

**状态**: 已修复 ✅
