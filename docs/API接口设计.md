# 廿一札记 · API 接口设计文档

> 版本：V1.1
> 配套：《项目需求说明书 PRD V1.3》《数据库设计文档 V1.1》
> 技术栈：FastAPI + Vue 3 + MySQL｜鉴权：Cookie-Session｜部署：Nginx 同源
> 文档用途：作为前后端接口契约。前端按此写请求，后端按此实现，任何变更需同步更新本文档。

---

## 目录

1. 通用约定
2. 鉴权与会话
3. 接口总览
4. 认证模块 `/api/auth`
5. 记录模块 `/api/records`
6. 图片模块 `/api/photos`
7. 分类与标签 `/api/categories` `/api/tags`
8. 作品集 `/api/works`
9. 收藏馆 `/api/media`
10. 目标与成长 `/api/goals`
11. 搜索与归档 `/api/search`
12. 工作台与统计 `/api/dashboard`
13. 回收站 `/api/recycle`
14. 设置与备份 `/api/settings`
15. 前端对接要点
16. 版本记录

---

## 1. 通用约定

### 1.1 基础信息

| 项目 | 约定 |
|---|---|
| 根路径 | 所有接口以 `/api` 开头 |
| 数据格式 | 请求体与响应体统一 `application/json; charset=utf-8` |
| 文件上传除外 | `multipart/form-data` |
| 时间格式 | 字符串 `YYYY-MM-DD HH:mm:ss`；纯日期 `YYYY-MM-DD` |
| 字段命名 | 一律 `snake_case`（与数据库保持一致，前端不做驼峰转换，减少出错） |
| 字符编码 | UTF-8 |

### 1.2 统一响应结构

所有接口（含错误）都返回同一层壳：

```json
{
  "code": 0,
  "message": "ok",
  "data": {}
}
```

| 字段 | 说明 |
|---|---|
| `code` | 业务状态码，`0` 表示成功；非 0 见 1.4 |
| `message` | 人类可读的信息，失败时可直接展示给用户 |
| `data` | 业务数据；无数据时为 `null` 或 `{}` |

**同时保留 HTTP 状态码**：成功 200，参数错误 400，未登录 401，无权限 403，不存在 404，频率限制 429，服务器错误 500。前端可只判断 `code`，但 HTTP 状态码必须正确——这是给监控和日志用的。

### 1.3 分页约定

所有列表接口统一用这三个参数：

| 参数 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `page` | int | 1 | 页码，从 1 开始 |
| `page_size` | int | 20 | 每页条数，最大 100 |
| `order` | string | 由接口决定 | `asc` / `desc` |

列表返回结构统一：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [],
    "total": 1284,
    "page": 1,
    "page_size": 20,
    "has_more": true
  }
}
```

### 1.4 业务错误码

| code | HTTP | 含义 | 前端处理 |
|---|---|---|---|
| 0 | 200 | 成功 | 正常渲染 |
| 40001 | 400 | 参数校验失败 | 表单字段标红，展示 `message` |
| 40101 | 401 | 未登录或会话过期 | 清空状态，跳登录页 |
| 40301 | 403 | 无权限（非本人数据） | 提示"无权访问" |
| 40401 | 404 | 资源不存在 | 展示空状态 |
| 40901 | 409 | 状态冲突（如重复标签） | 提示并允许覆盖 |
| 41301 | 413 | 文件过大 | 提示限制大小 |
| 41501 | 415 | 文件类型不支持 | 提示支持的格式 |
| 42901 | 429 | 操作过于频繁 | 提示稍后再试 |
| 50001 | 500 | 服务器内部错误 | 提示"暂时读不出来，点此重试" |

### 1.5 通用查询参数（多数列表接口共用）

| 参数 | 说明 |
|---|---|
| `category_id` | 按分类筛选 |
| `tag_id` | 按标签筛选 |
| `mood` | 按心情筛选 |
| `start_date` / `end_date` | 时间范围，`YYYY-MM-DD` |
| `has_photo` | `true` / `false`，是否有图 |
| `keyword` | 关键词（简单列表接口支持） |

---

## 2. 鉴权与会话

### 2.1 机制

- 登录成功后，服务端在 `session` 表写入一条会话，并在响应里 `Set-Cookie: session_id=xxx`。
- 之后所有请求由浏览器自动携带该 Cookie，后端中间件解析出 `user_id`。
- **前端不需要也不应该手动传 `user_id`**，后端一律从会话取。

### 2.2 Cookie 属性（后端必须这样设）

| 属性 | 值 |
|---|---|
| `HttpOnly` | `true` |
| `SameSite` | `Lax` |
| `Secure` | 生产环境 `true`（HTTPS） |
| `Path` | `/` |
| `Max-Age` | 7 天（可按需调至 30 天） |

### 2.3 需要登录的接口

除 `POST /api/auth/login` 外，**所有接口都要求登录**。未登录统一返回：

```json
{"code": 40101, "message": "请先登录", "data": null}
```

### 2.4 CSRF 防护

`SameSite=Lax` 已覆盖大部分场景。若要更稳，对所有写操作（POST / PUT / PATCH / DELETE）要求带请求头：

```
X-Requested-With: XMLHttpRequest
```

后端校验该头存在，缺失返回 `40301`。

---

## 3. 接口总览

| 模块 | 方法 | 路径 | 说明 |
|---|---|---|---|
| 认证 | POST | `/api/auth/login` | 登录 |
| | POST | `/api/auth/logout` | 登出 |
| | GET | `/api/auth/me` | 当前登录状态 |
| 记录 | GET | `/api/records` | 记录列表（时间线 / 归档共用） |
| | GET | `/api/records/{id}` | 记录详情 |
| | POST | `/api/records` | 新建记录 |
| | PUT | `/api/records/{id}` | 更新记录 |
| | DELETE | `/api/records/{id}` | 删除（逻辑删除） |
| | GET | `/api/records/drafts` | 草稿箱 |
| | POST | `/api/records/autosave` | 自动保存草稿 |
| 图片 | POST | `/api/photos` | 上传图片 |
| | GET | `/api/photos` | 相册列表 |
| | GET | `/api/photos/{id}` | 单张详情 |
| | PATCH | `/api/photos/{id}` | 排序 / 归属 / 设封面 |
| | POST | `/api/photos/{id}/rendered` | 上传美化后的图 |
| | DELETE | `/api/photos/{id}` | 删除 |
| 分类 | GET | `/api/categories` | 分类列表（含计数） |
| | POST | `/api/categories` | 新建分类 |
| | PUT | `/api/categories/{id}` | 修改分类 |
| | DELETE | `/api/categories/{id}` | 删除分类 |
| 标签 | GET | `/api/tags` | 标签列表 |
| | GET | `/api/tags/cloud` | 标签云（含频次） |
| 作品 | GET | `/api/works` | 作品列表 |
| | GET | `/api/works/{id}` | 作品详情 |
| | POST | `/api/works` | 新建作品 |
| | PUT | `/api/works/{id}` | 更新作品 |
| | DELETE | `/api/works/{id}` | 删除作品 |
| | PATCH | `/api/works/sort` | 批量调整排序 |
| 收藏 | GET | `/api/media` | 影音书列表 |
| | POST | `/api/media` | 新增条目 |
| | PUT | `/api/media/{id}` | 更新 |
| | DELETE | `/api/media/{id}` | 删除 |
| 摘抄 | GET | `/api/quotes` | 摘抄墙列表（可按 `media_id` 筛选） |
| | POST | `/api/quotes` | 新增摘抄 |
| | PUT | `/api/quotes/{id}` | 更新摘抄 |
| | DELETE | `/api/quotes/{id}` | 删除摘抄 |
| 模板 | GET | `/api/templates` | 美化模板列表（内置 + 我的模板） |
| | POST | `/api/templates` | 保存自定义模板 |
| | PUT | `/api/templates/{id}` | 更新自定义模板 |
| | DELETE | `/api/templates/{id}` | 删除自定义模板 |
| 目标 | GET | `/api/wishes` | 愿望列表 |
| | POST | `/api/wishes` | 新增愿望 |
| | PUT | `/api/wishes/{id}` | 更新愿望 |
| | DELETE | `/api/wishes/{id}` | 删除愿望 |
| | GET | `/api/achievements` | 成就列表 |
| | POST | `/api/achievements` | 新增成就 |
| | PUT | `/api/achievements/{id}` | 更新成就 |
| | DELETE | `/api/achievements/{id}` | 删除成就 |
| | GET | `/api/emotions` | 情绪记录列表 |
| | POST | `/api/emotions` | 情绪打卡 |
| | GET | `/api/emotions/summary` | 情绪月度/年度统计 |
| 搜索 | GET | `/api/search` | 全局搜索 |
| 工作台 | GET | `/api/dashboard/summary` | 首页统计 |
| | GET | `/api/dashboard/density` | 时间线密度条 |
| 回收站 | GET | `/api/recycle` | 回收站列表 |
| | POST | `/api/recycle/{id}/restore` | 恢复 |
| 设置 | GET | `/api/settings` | 读取设置 |
| | PUT | `/api/settings` | 更新设置 |
| | GET | `/api/settings/export` | 导出 JSON 备份 |
| | GET | `/api/settings/export/markdown` | 导出 Markdown 包 |
| | POST | `/api/settings/import` | 导入备份（JSON） |

---

## 4. 认证模块 `/api/auth`

### 4.1 登录

```
POST /api/auth/login
```

**请求**

```json
{
  "username": "admin",
  "password": "******"
}
```

**成功响应**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "user": { "id": 1, "username": "admin", "nickname": "我" }
  }
}
```

响应头会带 `Set-Cookie: session_id=...; HttpOnly; SameSite=Lax`。

**错误**

| code | 场景 |
|---|---|
| 40001 | 用户名或密码为空 |
| 40101 | 用户名或密码错误（**不区分提示"用户不存在"和"密码错"**，避免泄露信息） |
| 42901 | 连续失败 5 次，锁定 10 分钟 |

### 4.2 登出

```
POST /api/auth/logout
```

删除服务端会话并清空 Cookie。返回 `data: null`。

### 4.3 当前登录状态

```
GET /api/auth/me
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": { "id": 1, "username": "admin", "nickname": "我", "signature": "此站赠予二十一岁的我…" }
}
```

前端启动时先调这个接口判断是否已登录。

---

## 5. 记录模块 `/api/records`

### 5.1 记录列表

```
GET /api/records
```

**查询参数**

| 参数 | 类型 | 说明 |
|---|---|---|
| `page` / `page_size` | int | 分页 |
| `category_id` | int | 分类筛选 |
| `tag_id` | int | 标签筛选 |
| `mood` | string | 心情筛选（很好/愉快/平静/疲惫/低落/复杂） |
| `record_type` | int | 类型筛选：0 图文日记 / 1 一句话 / 2 便签 / 3 作品进度 |
| `start_date` / `end_date` | string | 时间范围 |
| `has_photo` | bool | 只看有图的 |
| `is_draft` | bool | 默认 false（不返回草稿） |
| `include_note` | bool | 默认 false（时间线主列表不含便签；归档/搜索时可传 true） |
| `order` | string | 默认 `desc`（按 `created_at`） |

**成功响应**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 1024,
        "record_type": 0,
        "title": "三月十四的集市",
        "excerpt": "风很大，买了两个手作耳环…",
        "mood": "愉快",
        "location": "济南",
        "category": { "id": 1, "name": "生活", "color": "#626C59" },
        "tags": [{ "id": 12, "name": "集市" }],
        "cover": { "id": 501, "thumbnail_path": "/uploads/thumb/2026/03/501.jpg" },
        "photo_count": 3,
        "is_pinned": false,
        "created_at": "2026-03-14 16:20:00"
      }
    ],
    "total": 1284,
    "page": 1,
    "page_size": 20,
    "has_more": true
  }
}
```

> `excerpt` 由后端把 Markdown 转纯文本后截取前 100 字，前端不再自己截——保证时间线卡片和列表摘要一致。

### 5.2 记录详情

```
GET /api/records/{id}
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 1024,
    "record_type": 0,
    "title": "三月十四的集市",
    "content": "风很大，买了两个**手作耳环**…",
    "content_format": "markdown",
    "mood": "愉快",
    "location": "济南",
    "category": { "id": 1, "name": "生活", "color": "#626C59" },
    "tags": [{ "id": 12, "name": "集市" }],
    "photos": [
      { "id": 501, "original_path": "...", "medium_path": "...", "processed_path": "...", "thumbnail_path": "...", "width": 3000, "height": 2000, "sort": 0, "is_cover": true }
    ],
    "links": [
      { "target_type": "wish", "target_id": 21, "title": "学完 Docker" }
    ],
    "is_draft": false,
    "is_pinned": false,
    "visibility": 0,
    "created_at": "2026-03-14 16:20:00",
    "updated_at": "2026-03-14 16:25:00",
    "prev_id": 1023,
    "next_id": 1025
  }
}
```

> `prev_id` / `next_id` 用于详情页的「上一条/下一条」导航，由后端一次算好，前端不用再查。
> `links` 是该记录关联的愿望 / 作品，来自 `record_link` 表。

`content_format` 固定为 `markdown`。V1.0 全站统一 Markdown 存储，前端用 Markdown 编辑器（md-editor-v3）产出，展示时 `markdown-it` 渲染 + `DOMPurify` 清洗。**不再支持 html 富文本入库**——避免两种格式并存导致导出、摘要、搜索各写一套。

### 5.3 新建记录

```
POST /api/records
```

**请求**

```json
{
  "record_type": 0,
  "title": "三月十四的集市",
  "content": "风很大，买了两个**手作耳环**…",
  "category_id": 1,
  "tag_ids": [12, 13],
  "mood": "愉快",
  "location": "济南",
  "photo_ids": [501, 502],
  "links": [{ "target_type": "wish", "target_id": 21 }],
  "is_pinned": false,
  "is_draft": false,
  "created_at": "2026-03-14 16:20:00"
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `record_type` | 否 | 0 图文日记（默认）/ 1 一句话 / 2 便签 / 3 作品进度 |
| `title` | 否 | 可为空，一句话速记就只有 `content` |
| `content` | 是 | 正文，Markdown |
| `category_id` | 是 | 必须属于已有分类（便签类型可为空） |
| `tag_ids` | 否 | 新建标签请先调标签接口，或直接传 `new_tags: ["集市"]` 由后端自动创建 |
| `mood` | 否 | 固定 6 档：很好/愉快/平静/疲惫/低落/复杂 |
| `location` | 否 | 地点，自由文本 |
| `photo_ids` | 否 | 已在 `POST /api/photos` 上传的图片 id |
| `links` | 否 | 关联愿望 / 作品，写入 `record_link` 表 |
| `is_pinned` | 否 | 默认 `false` |
| `is_draft` | 否 | 默认 `false` |
| `created_at` | 否 | 不传则用当前时间；用户可以手动改（改的就是这个字段） |

**成功**

```json
{ "code": 0, "message": "ok", "data": { "id": 1024, "created_at": "2026-03-14 16:20:00" } }
```

### 5.4 更新记录

```
PUT /api/records/{id}
```

请求体同新建，只传需要修改的字段即可（后端按字段合并）。修改 `created_at` 会改变它在时间线上的位置，属正常行为。

### 5.5 删除记录

```
DELETE /api/records/{id}
```

逻辑删除：置 `is_deleted = 1`、写入 `deleted_at`。返回 `data: null`。可在回收站恢复。

### 5.6 草稿箱

```
GET /api/records/drafts
```

返回 `is_draft = 1` 的记录列表，按 `updated_at` 倒序。结构同 5.1。

### 5.7 自动保存草稿

```
POST /api/records/autosave
```

用于编辑页每 8 秒自动保存，避免打断写作。

**请求**

```json
{ "id": 1024, "title": "未完成的日记", "content": "<p>写到一半…</p>" }
```

`id` 可为空（首次自动保存时后端会创建一条草稿并返回 id）。

**成功**

```json
{ "code": 0, "message": "ok", "data": { "id": 1024, "saved_at": "2026-03-14 16:23:11" } }
```

> 这个接口要轻量，不做图片处理、不做索引更新，只写库，保证 8 秒一次也不拖性能。

---

## 6. 图片模块 `/api/photos`

### 6.1 上传图片

```
POST /api/photos
Content-Type: multipart/form-data
```

**请求字段**

| 字段 | 类型 | 说明 |
|---|---|---|
| `file` | file | 图片文件 |
| `record_id` | int | 可选，直接归属某条记录 |

**限制**

- 单文件 ≤ 10MB
- 允许 `jpg` / `jpeg` / `png` / `webp`
- 后端自动生成缩略图（240px 长边），并记录原图尺寸
- 文件按 `uploads/{年}/{月}/` 存放，文件名重命名为随机串 + 原扩展名（防止中文名和路径注入）

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "id": 501,
    "original_path": "/uploads/original/2026/03/a1b2c3d4.jpg",
    "medium_path": "/uploads/medium/2026/03/a1b2c3d4.jpg",
    "thumbnail_path": "/uploads/thumbnail/2026/03/a1b2c3d4.jpg",
    "width": 3000,
    "height": 2000,
    "file_size": 2148576
  }
}
```

**错误**：`41301` 文件过大；`41501` 类型不支持。

### 6.2 相册列表

```
GET /api/photos
```

**查询参数**

| 参数 | 说明 |
|---|---|
| `page` / `page_size` | 分页 |
| `record_id` | 只看某条记录的图 |
| `has_processed` | `true` 只看已美化的；`false` 只看未美化 |
| `start_date` / `end_date` | 按上传时间筛选 |

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 501,
        "thumbnail_path": "/uploads/thumbnail/2026/03/a1b2c3d4.jpg",
        "medium_path": "/uploads/medium/2026/03/a1b2c3d4.jpg",
        "original_path": "/uploads/original/2026/03/a1b2c3d4.jpg",
        "processed_path": "/uploads/processed/2026/03/a1b2c3d4.jpg",
        "width": 3000,
        "height": 2000,
        "record_id": 1024,
        "record_title": "三月十四的集市",
        "is_cover": true,
        "created_at": "2026-03-14 16:18:00"
      }
    ],
    "total": 3906,
    "page": 1,
    "page_size": 20,
    "has_more": true
  }
}
```

> 瀑布流需要宽高比，所以 `width` / `height` 必须返回，前端据此排布。

### 6.3 单张详情

```
GET /api/photos/{id}
```

返回单个图片对象（字段同 6.2 的列表项）。

### 6.4 更新图片属性

```
PATCH /api/photos/{id}
```

**请求**

```json
{ "record_id": 1024, "sort": 0, "is_cover": true }
```

用于：把图片挂到某条记录、调整记录内排序、设为封面。

> `is_cover: true` 时，后端自动把同记录下其他图的 `is_cover` 置为 `false`，保证每条记录至多一张封面。

### 6.5 上传美化后的图片

```
POST /api/photos/{id}/rendered
Content-Type: multipart/form-data
```

前端 Canvas 美化完成后，把合成结果作为 `file` 上传，后端保存到 `processed_path`，**不覆盖原图**。

**成功**

```json
{ "code": 0, "message": "ok", "data": { "id": 501, "processed_path": "/uploads/processed/2026/03/a1b2c3d4.jpg" } }
```

> 说明：模板参数（边框宽度、滤镜强度等）不上传后端，只存最终图片。这样后端不承担图像处理，也符合 PRD 里"美化全在前端"的约定。

### 6.6 删除图片

```
DELETE /api/photos/{id}
```

逻辑删除（写入 `deleted_at`），与所属记录的关联一并解除，进回收站可恢复。物理文件延后 30 天由定时任务清理。

### 6.7 美化模板 `/api/templates`

美化工坊的模板是「边框 + 滤镜 + 文字位置」的 JSON 参数配置，不是成品图。内置模板和用户保存的「我的模板」走同一套接口，用 `is_builtin` 区分。

```
GET    /api/templates
POST   /api/templates
PUT    /api/templates/{id}
DELETE /api/templates/{id}
```

**GET 成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 1,
        "name": "经典拍立得",
        "type": "polaroid",
        "config": { "border": 24, "bottom_space": 80, "date_stamp": true, "font": "serif" },
        "preview_path": "/uploads/templates/polaroid-classic.png",
        "is_builtin": true
      }
    ]
  }
}
```

**POST 请求**

```json
{
  "name": "我的胶片",
  "type": "film",
  "config": { "grain": 0.4, "vignette": 0.3, "sprocket": "classic", "roll_no": "21A" }
}
```

| 约束 | 说明 |
|---|---|
| 内置模板只读 | `is_builtin = true` 的模板不允许 PUT / DELETE，返回 `40301` |
| `type` 取值 | `polaroid` / `film` / `paper` / `stamp` / `sticker` / `geometric` |
| `config` | 自由 JSON，字段由前端模板渲染器定义，后端不校验内部结构 |

---

## 7. 分类与标签

### 7.1 分类列表（含计数）

```
GET /api/categories
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      { "id": 1, "name": "生活", "color": "#626C59", "sort": 1, "record_count": 486 },
      { "id": 2, "name": "学习", "color": "#94A8BE", "sort": 2, "record_count": 312 }
    ]
  }
}
```

> `record_count` 由后端统计，前端不再自己去数——归档页的分类树直接用它。

### 7.2 新建 / 修改 / 删除分类

```
POST   /api/categories         { "name": "旅行", "color": "#8B7355", "sort": 6 }
PUT    /api/categories/{id}    同上（按字段合并）
DELETE /api/categories/{id}
```

**约束**：删除分类时，若该分类下还有记录，返回 `40901` 并提示"该分类下还有 486 条记录，请先归到其他分类"。不做自动迁移，避免误操作。

### 7.3 标签列表

```
GET /api/tags
```

返回全部标签（含使用次数），用于写记录时的"常用标签"选择。

### 7.4 标签云

```
GET /api/tags/cloud?limit=50
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      { "id": 12, "name": "集市", "count": 48 },
      { "id": 13, "name": "小猫", "count": 36 }
    ]
  }
}
```

前端按 `count` 映射字号和颜色深浅。

---

## 8. 作品集 `/api/works`

### 8.1 作品列表

```
GET /api/works?status=&page=&page_size=&order=
```

`status`：`0` 进行中 / `1` 已完成 / `2` 已归档；不传返回全部。默认按 `sort` 升序。

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 3,
        "name": "StoryLex",
        "intro": "跨端英语学习工具，支持文章精读与词汇辨析",
        "tech_stack": ["FastAPI", "MySQL", "Flutter"],
        "status": 0,
        "cover": { "id": 601, "thumbnail_path": "/uploads/thumb/works/601.jpg" },
        "preview_url": "https://...",
        "repo_url": "https://github.com/...",
        "start_at": "2026-06-01",
        "sort": 1
      }
    ],
    "total": 6,
    "page": 1,
    "page_size": 20,
    "has_more": false
  }
}
```

> 注意：数据库里 `tech_stack` 是逗号分隔字符串，**接口层转成数组返回**，前端直接用，不用自己 split。

### 8.2 作品详情

```
GET /api/works/{id}
```

在 8.1 的字段基础上增加 `description`（Markdown）、`related_records`（通过 `record_link` 关联的开发日志记录摘要列表，按时间倒序）。

### 8.3 新建 / 更新 / 删除

```
POST   /api/works
PUT    /api/works/{id}
DELETE /api/works/{id}
```

请求示例：

```json
{
  "name": "StoryLex",
  "intro": "跨端英语学习工具",
  "description": "<p>背景…</p>",
  "tech_stack": ["FastAPI", "MySQL"],
  "status": 0,
  "preview_url": "https://...",
  "repo_url": "https://...",
  "cover_photo_id": 601,
  "start_at": "2026-06-01",
  "finish_at": null
}
```

### 8.4 批量调整排序

```
PATCH /api/works/sort
```

**请求**

```json
{ "items": [{ "id": 3, "sort": 1 }, { "id": 5, "sort": 2 }] }
```

用于作品卡片拖拽排序后一次性提交。

---

## 9. 收藏馆 `/api/media`

### 9.1 列表

```
GET /api/media?type=movie&status=&page=&page_size=
```

`type`：`movie` / `drama` / `music` / `book`；不传返回全部。
`status`：`0` 待看/待听 / `1` 进行中 / `2` 已完成 / `3` 弃了。

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 88,
        "type": "drama",
        "title": "甄嬛传",
        "creator": "郑晓龙",
        "cover_path": "/uploads/covers/88.jpg",
        "status": 2,
        "rating": 5,
        "remark": "看了第三遍，还是那句『臣妾做不到』…",
        "finish_at": "2026-02-20"
      }
    ],
    "total": 86,
    "page": 1,
    "page_size": 20,
    "has_more": true
  }
}
```

### 9.2 新增 / 更新 / 删除

```
POST   /api/media      { "type": "music", "title": "...", "creator": "...", "status": 0, "rating": null, "remark": "" }
PUT    /api/media/{id}
DELETE /api/media/{id}
```

`rating` 为 1~5 整数或 `null`；`status` 改为 `2`（已完成）时后端自动补 `finish_at` 为当天。

### 9.3 摘抄 `/api/quotes`

收藏馆「摘抄墙」的数据来源。摘抄挂在收藏条目（`media_id`）下。

```
GET    /api/quotes?media_id=&page=&page_size=
POST   /api/quotes
PUT    /api/quotes/{id}
DELETE /api/quotes/{id}
```

**GET 成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 301,
        "media_id": 88,
        "media_title": "甄嬛传",
        "media_type": "drama",
        "content": "臣妾做不到啊。",
        "position": "第 43 集",
        "created_at": "2026-02-20 21:00:00"
      }
    ],
    "total": 57,
    "page": 1,
    "page_size": 20,
    "has_more": true
  }
}
```

**POST 请求**

```json
{ "media_id": 88, "content": "……", "position": "第 43 集" }
```

> 摘抄墙按 `created_at` 倒序横向滚动展示；条目详情抽屉里的摘抄用 `media_id` 过滤。

---

## 10. 目标与成长 `/api/goals`

### 10.1 愿望清单

```
GET /api/wishes?status=
```

`status`：`0` 想去做 / `1` 在做 / `2` 已完成 / `3` 已搁置。

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "id": 21,
        "title": "学完 Docker",
        "content": "",
        "status": 1,
        "progress": 60,
        "shelve_reason": "",
        "expect_finish_at": "2026-12-31",
        "finish_at": null,
        "related_record_count": 8
      }
    ],
    "total": 12
  }
}
```

```json
POST   /api/wishes    { "title": "学完 Docker", "status": 0, "progress": 0, "expect_finish_at": "2026-12-31" }
PUT    /api/wishes/{id}   同上（按字段合并；改 status 为 3 时必须带 shelve_reason）
DELETE /api/wishes/{id}
```

**约束**：`status = 3`（已搁置）时 `shelve_reason` 必填，否则返回 `40001`。这是设计文档里那条"不能只记录成功"的落地。

### 10.2 成就

```
GET    /api/achievements?page=&page_size=
POST   /api/achievements   { "title": "独立完成第一个全栈项目", "remark": "...", "finish_at": "2026-05-01", "wish_id": 21 }
PUT    /api/achievements/{id}
DELETE /api/achievements/{id}
```

`is_pinned` 用于首页展示，最多 3 条，后端在设置第 4 条时自动取消最早那条。

### 10.3 情绪打卡

```
POST /api/emotions   { "emotion": "平静", "remark": "", "record_date": "2026-03-14", "record_id": 1024 }
GET  /api/emotions?start_date=&end_date=
```

**约束**：同一天同一 `record_id` 只保留最新一条（覆盖更新），避免重复。

### 10.4 情绪统计

```
GET /api/emotions/summary?year=2026
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "year": 2026,
    "days": [
      { "date": "2026-03-14", "emotion": "愉快", "count": 2 },
      { "date": "2026-03-15", "emotion": "平静", "count": 1 }
    ],
    "monthly": [
      { "month": 1, "dominant_emotion": "平静", "count": 18 },
      { "month": 2, "dominant_emotion": "愉快", "count": 21 }
    ],
    "summary_text": "这一年你记录最多的心情是平静，共 128 天。"
  }
}
```

> `summary_text` 由后端生成，措辞平实，不给鸡汤。前端直接展示。

---

## 11. 搜索与归档 `/api/search`

```
GET /api/search?q=集市&type=record&page=&page_size=
```

**参数**

| 参数 | 说明 |
|---|---|
| `q` | 关键词，必填（可空但会返回 40001） |
| `type` | `record` / `work` / `media` / `photo` / `all`，默认 `record` |
| `category_id` / `tag_id` / `mood` | 组合筛选 |
| `start_date` / `end_date` | 时间范围 |

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      {
        "type": "record",
        "id": 1024,
        "title": "三月十四的集市",
        "highlight": "风很大，买了两个手作耳环，还遇到一只橘猫…",
        "thumbnail_path": "/uploads/thumb/2026/03/501.jpg",
        "category": { "id": 1, "name": "生活" },
        "created_at": "2026-03-14 16:20:00"
      }
    ],
    "total": 36,
    "page": 1,
    "page_size": 20,
    "has_more": true
  }
}
```

> `highlight` 由后端截取命中词前后各 30 字，并可用 `<em>` 包裹命中词，前端直接渲染高亮。

**性能约定**：`LIKE` 查询在 1000 条内响应 < 300ms；超过后前端加防抖、后端加缓存，不做全文索引（V1.0 不做）。

---

## 12. 工作台与统计 `/api/dashboard`

### 12.1 首页统计

```
GET /api/dashboard/summary
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "record_count": 1284,
    "photo_count": 3906,
    "work_count": 6,
    "achievement_count": 14,
    "continuous_days": 12,
    "today": { "date": "2026-03-14", "record_count": 2, "photo_count": 5 },
    "recent_records": [],
    "recent_photo": { "id": 501, "thumbnail_path": "..." },
    "ongoing_wishes": [],
    "today_emotion": "愉快"
  }
}
```

一次请求把首页所有数据取回，避免首页发 8 个请求。

### 12.2 时间线密度条

```
GET /api/dashboard/density?year=2026
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "year": 2026,
    "months": [
      { "month": 1, "count": 18, "level": 2 },
      { "month": 2, "count": 21, "level": 2 },
      { "month": 3, "count": 46, "level": 4 }
    ],
    "max_count": 52
  }
}
```

`level` 为 0~4 的档位，由后端按 `count` 分档算好，前端只负责按档位取色，避免前端各自算一套。

---

## 13. 回收站 `/api/recycle`

### 13.1 回收站列表

```
GET /api/recycle?type=record&page=&page_size=
```

`type`：`record` / `photo` / `work` / `media`（V1.0 只做 `record` 和 `photo`，其余预留）。

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "list": [
      { "id": 987, "type": "record", "title": "写坏的草稿", "deleted_at": "2026-03-10 20:11:00", "days_left": 23 }
    ],
    "total": 4
  }
}
```

`days_left` 表示还有几天被永久清理，前端可显示"23 天后清除"。

### 13.2 恢复

```
POST /api/recycle/{id}/restore
```

置 `is_deleted = 0`、清空 `deleted_at`。返回 `data: null`。

---

## 14. 设置与备份 `/api/settings`

### 14.1 读取设置

```
GET /api/settings
```

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "theme": "archive",
    "dark_mode": "auto",
    "font_size": "normal",
    "nickname": "我",
    "signature": "此站赠予二十一岁的我…",
    "default_category_id": 1,
    "default_visibility": 0,
    "auto_media_record": true
  }
}
```

`theme` 取值：`archive`（复古档案）/ `cream`（奶油手账）/ `minimal`（极简留白）/ `geometric`（几何清爽）。

### 14.2 更新设置

```
PUT /api/settings
```

只传要改的字段，按字段合并。返回更新后的完整设置。

### 14.3 导出 JSON 备份

```
GET /api/settings/export
```

返回 `application/json` 文件流，`Content-Disposition: attachment; filename="memory-backup-20261107.json"`。

**文件结构**

```json
{
  "version": "1.0",
  "exported_at": "2026-11-07 16:00:00",
  "user": {},
  "categories": [],
  "tags": [],
  "records": [],
  "photos": [],
  "works": [],
  "media": [],
  "wishes": [],
  "achievements": [],
  "emotions": []
}
```

> 导出包含图片的**相对路径**，图片本体另行打包（14.4）。这样 JSON 体积小，结构清晰。

### 14.4 导出 Markdown 包

```
GET /api/settings/export/markdown
```

返回 `application/zip`，内部结构：

```
records/2026/03/2026-03-14-三月十四的集市.md
records/2026/02/...
works/StoryLex.md
media/影视-甄嬛传.md
images/2026/03/a1b2c3d4.jpg
```

每条记录的 Markdown 头部带 YAML 元信息（标题、分类、标签、心情、时间），正文为 Markdown 原文。

> 这个出口很重要：万一哪天不想要这个网站了，数据还能以人类可读的形式留下来。

### 14.5 导入备份

```
POST /api/settings/import
Content-Type: multipart/form-data
```

上传 `14.3` 导出的 JSON 备份文件，服务端解析后按 `user_id` 导入。

| 参数 | 说明 |
|---|---|
| `file` | 备份 JSON 文件，必填 |
| `mode` | `merge`（默认，按 id 跳过已存在记录）/ `overwrite`（清空当前用户全部数据后导入，需二次确认） |

**成功**

```json
{
  "code": 0,
  "message": "ok",
  "data": { "imported": { "records": 120, "photos": 300, "works": 5 }, "skipped": 3 }
}
```

| 约束 | 说明 |
|---|---|
| 版本校验 | 文件 `version` 不兼容时返回 `40001` |
| 图片 | 导入只恢复数据库记录与图片路径引用；图片本体需随 Markdown 包或手动拷贝回 `storage` 目录，缺失文件的图片记录保留但标记路径失效 |
| 安全 | 导入内容中的 `password_hash`、`session` 一律忽略 |

> 「能出不能进」等于没有迁移能力。这个接口是换服务器、重装环境时的恢复通道，V1.0 必须做。

---

## 15. 前端对接要点

这一节给写前端的人（也就是你）看，能少踩不少坑。

**15.1 Axios 统一配置**

```js
const api = axios.create({
  baseURL: '/api',        // 同源部署，Nginx 反代到 FastAPI
  timeout: 15000,
  headers: { 'X-Requested-With': 'XMLHttpRequest' }
})
```

同源部署下**不需要** `withCredentials`。只有当前后端不同域名时才需要，且此时后端 CORS 必须 `allow_credentials=True` 且指定具体 origin（不能用 `*`）。

**15.2 401 统一拦截**

```js
api.interceptors.response.use(
  res => res.data,
  err => {
    if (err.response?.status === 401) {
      // 清空本地状态，跳登录页，不要弹一堆 toast
      router.push('/login')
    }
    return Promise.reject(err)
  }
)
```

**15.3 启动时校验登录态**

```js
const me = await api.get('/auth/me')   // 未登录会 401，被拦截器接住
```

**15.4 图片美化后的上传时机**

前端 Canvas 合成出 Blob 后，调 `POST /api/photos/{id}/rendered` 上传，拿到 `processed_path` 再写入记录。**不要**把 base64 塞进记录正文——正文会变得巨大，而且导出时不可用。

**15.5 时间线分页策略**

横向轨道每次请求 30 条（`page_size=30`），拖到接近边缘时预取下一页。**不要**一次性拉全量——记录到 2000 条时前端会直接卡死。

**15.6 自动保存节流**

编辑页每 8 秒调一次 `/records/autosave`，**且只在内容有变化时调**。没有改动就不发请求，避免无意义写入。

**15.7 字段命名**

接口一律 `snake_case`，前端直接绑定，不做驼峰转换。少一层转换就少一类 bug。

---

## 16. 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| V1.0 | 2026-11-07 | 初稿：9 个模块、约 45 个接口、统一响应结构、错误码表、前端对接要点 |
| V1.1 | 2026-11-07 | 正文统一 Markdown（去掉 html 富文本）；记录补 `record_type` / `location` / `is_pinned` / `links`；图片补 `medium_path` / `is_cover` / 回收站语义；新增摘抄 `/api/quotes`、美化模板 `/api/templates`、导入 `/api/settings/import`；作品详情的开发日志改由 `record_link` 关联 |

> （注：部分内容由豆包 AI 生成）