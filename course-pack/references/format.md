# 题架课程包 v2

## 目录

- `course.json` 是课程信息，必填 `schemaVersion`（值为 `2`）、`courseId`、`title`。可填 `description` 和 `cover`。见 [course.schema.json](course.schema.json)。
- `questions.json` 是至少含一道主观题的数组。见 [questions.schema.json](questions.schema.json)。
- `assets/` 放课程实际引用的 PNG、JPEG、WebP 或 GIF。路径相对课程文件夹，以 `assets/` 开头，用 `/` 分隔。所有引用都必须能在 `assets/` 内找到可打开的图片。

两个 JSON 文件使用 UTF-8 编码。可对照[课程信息示例](example/course.json)和[题目示例](example/questions.json)。

## 题目

- 必填 `questionId`、`type`（值为 `subjective`）、题干 `prompt`、标准答案 `answer`、得分点 `rubric`。`courseId` 和 `questionId` 使用小写字母、数字、连字符或下划线。题目 ID 在同一课程内唯一，可用章号和原题号命名，避免以后增删题目时重新编号。
- `rubric` 至少有一项。每项包含题内唯一的 `id`、得分点文字 `criterion` 和相对权重 `weight`（大于 0，最多 1000）。照录原文给分比例。原文只给标准答案时，得分点取自该答案，可用等权。
- `images`、`explanationImages` 分别列出题图和解析图片。`explanation` 保存原文解析。原文含中文译文时，填入 `translation`，应用会在标准答案下方显示。
- `sources` 记录文件出处。每项用 `title` 写文档名，`locator` 写页码、章节或原题号。题干和答案分开时可分别记录位置。

## 更新同一课程

- 沿用旧包的 `courseId`。同一题沿用 `questionId` 和仍适用的得分点 ID。新题有独立 ID。
- `userEditedAnswer: true` 表示用户改过标准答案。沿用这份答案、相配的 `rubric`、解析和 `answerVersion`。原文出现不同答案时，交付时列出对应位置供用户核对。
- `answerVersion` 省略时按 1 处理。标准答案或得分点有变更时在旧版本上加 1。仅改排版或出处可沿用原版本。
- 应用会按题目 ID 关联已有作答和标记。`records/` 由应用管理，复制应用中的整份课程文件夹可迁移记录。

## 交付检查

用两份 Schema 检查 JSON，再核对题目 ID、题内得分点 ID、答案出处及图片路径。课程文件夹的顶层可直接选中导入。
