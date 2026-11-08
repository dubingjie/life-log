-- 廿一札记 · V1.0 建表与初始化数据
-- 依据《数据库设计文档 V1.1》，共 16 张表
-- 字符集 utf8mb4 / utf8mb4_unicode_ci，InnoDB，不使用数据库外键

CREATE DATABASE IF NOT EXISTS `memory`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `memory`;

SET NAMES utf8mb4;

-- 4.1 user 用户表
CREATE TABLE IF NOT EXISTS `user` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `username`      VARCHAR(50)  NOT NULL COMMENT '用户名',
  `password_hash` VARCHAR(255) NOT NULL COMMENT 'bcrypt 加密后的密码',
  `nickname`      VARCHAR(50)  DEFAULT '' COMMENT '昵称',
  `signature`     VARCHAR(200) DEFAULT '' COMMENT '个人签名（首页寄语）',
  `is_deleted`    TINYINT(1)   NOT NULL DEFAULT 0,
  `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.2 session 会话表（Cookie-Session）
CREATE TABLE IF NOT EXISTS `session` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `session_id` VARCHAR(128) NOT NULL COMMENT '会话标识，写入 Cookie',
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `expire_at`  DATETIME     NOT NULL COMMENT '过期时间',
  `user_agent` VARCHAR(512) DEFAULT '' COMMENT '设备信息',
  `ip`         VARCHAR(64)  DEFAULT '' COMMENT '登录 IP',
  `created_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_session_id` (`session_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_expire_at` (`expire_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.3 category 分类表
CREATE TABLE IF NOT EXISTS `category` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `name`       VARCHAR(50) NOT NULL COMMENT '分类名称',
  `color`      VARCHAR(20) DEFAULT '#a87c5c' COMMENT '展示色',
  `sort`       INT         NOT NULL DEFAULT 0 COMMENT '排序权重',
  `is_deleted` TINYINT(1)  NOT NULL DEFAULT 0,
  `created_at` DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.4 tag 标签表
CREATE TABLE IF NOT EXISTS `tag` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `name`       VARCHAR(50) NOT NULL COMMENT '标签名称',
  `is_deleted` TINYINT(1)  NOT NULL DEFAULT 0,
  `created_at` DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_tag` (`user_id`,`name`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.5 record 记录表（日记 / 复盘 / 碎碎念 / 便签）
CREATE TABLE IF NOT EXISTS `record` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`     BIGINT UNSIGNED NOT NULL,
  `category_id` BIGINT UNSIGNED NULL COMMENT '所属分类，可为空',
  `record_type` TINYINT      NOT NULL DEFAULT 0 COMMENT '0 图文日记，1 一句话碎念，2 碎片便签，3 作品进度',
  `title`       VARCHAR(200) NOT NULL DEFAULT '' COMMENT '标题（一句话速记可为空）',
  `content`     LONGTEXT     NOT NULL COMMENT '正文，Markdown 源码',
  `mood`        VARCHAR(30)  DEFAULT '' COMMENT '心情标记：很好/愉快/平静/疲惫/低落/复杂',
  `location`    VARCHAR(100) DEFAULT '' COMMENT '地点，可选',
  `is_pinned`   TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '是否置顶',
  `is_draft`    TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '0 已发布，1 草稿',
  `visibility`  TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '0 私密；预留 1 只读链接',
  `is_deleted`  TINYINT(1)   NOT NULL DEFAULT 0,
  `deleted_at`  DATETIME     NULL COMMENT '删除时间，回收站使用',
  `created_at`  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_category_id` (`category_id`),
  KEY `idx_created_at` (`created_at`),
  KEY `idx_is_draft` (`is_draft`),
  KEY `idx_record_type` (`record_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.6 record_tag 记录-标签中间表
CREATE TABLE IF NOT EXISTS `record_tag` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `record_id`  BIGINT UNSIGNED NOT NULL,
  `tag_id`     BIGINT UNSIGNED NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_record_tag` (`record_id`,`tag_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_record_id` (`record_id`),
  KEY `idx_tag_id` (`tag_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.7 photo 图片表
CREATE TABLE IF NOT EXISTS `photo` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`        BIGINT UNSIGNED NOT NULL,
  `record_id`      BIGINT UNSIGNED NULL COMMENT '归属记录；为空表示独立相册图片',
  `original_path`  VARCHAR(512) NOT NULL COMMENT '原图路径',
  `medium_path`    VARCHAR(512) DEFAULT '' COMMENT '中图路径（长边 1080，详情/大图浏览用）',
  `processed_path` VARCHAR(512) DEFAULT '' COMMENT '美化后图片路径，可为空',
  `thumbnail_path` VARCHAR(512) DEFAULT '' COMMENT '缩略图路径（长边 240，列表用）',
  `file_name`      VARCHAR(255) NOT NULL COMMENT '原始文件名',
  `file_size`      BIGINT NOT NULL DEFAULT 0 COMMENT '字节大小',
  `mime_type`      VARCHAR(100) NOT NULL,
  `width`          INT NOT NULL DEFAULT 0 COMMENT '原图宽度 px，瀑布流排版必需',
  `height`         INT NOT NULL DEFAULT 0 COMMENT '原图高度 px',
  `sort`           INT NOT NULL DEFAULT 0 COMMENT '同一记录内的排序',
  `is_cover`       TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否为所属记录的封面（每条记录至多一张）',
  `is_deleted`     TINYINT(1) NOT NULL DEFAULT 0,
  `deleted_at`     DATETIME NULL COMMENT '删除时间，回收站使用',
  `created_at`     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_record_id` (`record_id`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.8 work_project 作品表（作品集）
CREATE TABLE IF NOT EXISTS `work_project` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`        BIGINT UNSIGNED NOT NULL,
  `name`           VARCHAR(200) NOT NULL COMMENT '项目名称',
  `intro`          VARCHAR(500) DEFAULT '' COMMENT '一句话简介（卡片上显示）',
  `description`    LONGTEXT COMMENT '详细介绍：背景/做了什么/难题/方案',
  `tech_stack`     VARCHAR(300) DEFAULT '' COMMENT '技术栈，逗号分隔',
  `status`         TINYINT      NOT NULL DEFAULT 0 COMMENT '0 进行中，1 已完成，2 已归档',
  `preview_url`    VARCHAR(512) DEFAULT '' COMMENT '在线预览地址',
  `repo_url`       VARCHAR(512) DEFAULT '' COMMENT '代码仓库地址',
  `cover_photo_id` BIGINT UNSIGNED NULL COMMENT '封面图，关联 photo',
  `start_at`       DATE NULL COMMENT '开始时间',
  `finish_at`      DATE NULL COMMENT '完成时间',
  `sort`           INT NOT NULL DEFAULT 0 COMMENT '手动拖拽排序',
  `is_deleted`     TINYINT(1) NOT NULL DEFAULT 0,
  `created_at`     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.9 media_collection 影音书单收藏
CREATE TABLE IF NOT EXISTS `media_collection` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`      BIGINT UNSIGNED NOT NULL,
  `type`         VARCHAR(20) NOT NULL COMMENT 'movie/drama/music/book',
  `title`        VARCHAR(200) NOT NULL COMMENT '名称',
  `creator`      VARCHAR(100) DEFAULT '' COMMENT '导演 / 作者 / 歌手',
  `cover_path`   VARCHAR(512) DEFAULT '' COMMENT '封面图路径',
  `status`       TINYINT NOT NULL DEFAULT 0 COMMENT '0 待看/待听，1 进行中，2 已完成，3 弃了',
  `rating`       TINYINT DEFAULT NULL COMMENT '评分 1-5，可为空',
  `remark`       TEXT COMMENT '感想、观后感',
  `finish_at`    DATE NULL COMMENT '看完 / 读完日期',
  `is_deleted`   TINYINT(1) NOT NULL DEFAULT 0,
  `created_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_type` (`type`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.10 wish 愿望清单
CREATE TABLE IF NOT EXISTS `wish` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`         BIGINT UNSIGNED NOT NULL,
  `title`           VARCHAR(200) NOT NULL COMMENT '愿望标题',
  `content`         TEXT COMMENT '详细描述',
  `status`          TINYINT NOT NULL DEFAULT 0 COMMENT '0 想去做，1 在做，2 已完成，3 已搁置',
  `progress`        TINYINT NOT NULL DEFAULT 0 COMMENT '进度百分比 0-100',
  `shelve_reason`   TEXT COMMENT '搁置/放弃的原因（设计上要求保留）',
  `expect_finish_at` DATE NULL COMMENT '期望完成时间',
  `finish_at`       DATE NULL COMMENT '实际完成时间',
  `is_deleted`      TINYINT(1) NOT NULL DEFAULT 0,
  `created_at`      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.11 achievement 成就打卡表
CREATE TABLE IF NOT EXISTS `achievement` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `title`      VARCHAR(200) NOT NULL COMMENT '成就名称',
  `remark`     TEXT COMMENT '备注、过程记录',
  `wish_id`    BIGINT UNSIGNED NULL COMMENT '若由愿望完成生成，记录来源',
  `finish_at`  DATE NULL COMMENT '达成日期',
  `is_pinned`  TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否展示在首页（最多 3 条）',
  `is_deleted` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.12 emotion_record 情绪打卡记录
CREATE TABLE IF NOT EXISTS `emotion_record` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`     BIGINT UNSIGNED NOT NULL,
  `emotion`     VARCHAR(30) NOT NULL COMMENT '开心/愉快/平静/疲惫/低落/复杂',
  `remark`      VARCHAR(200) DEFAULT '' COMMENT '简短备注',
  `record_date` DATE NOT NULL COMMENT '情绪所属日期（按天聚合）',
  `record_id`   BIGINT UNSIGNED NULL COMMENT '来源记录，允许独立打卡',
  `is_deleted`  TINYINT(1) NOT NULL DEFAULT 0,
  `created_at`  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_record_date` (`record_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.13 record_link 记录关联表（记录 ↔ 愿望 / 作品）
CREATE TABLE IF NOT EXISTS `record_link` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`     BIGINT UNSIGNED NOT NULL,
  `record_id`   BIGINT UNSIGNED NOT NULL COMMENT '来源记录',
  `target_type` VARCHAR(20) NOT NULL COMMENT 'wish / work',
  `target_id`   BIGINT UNSIGNED NOT NULL COMMENT '关联对象 id',
  `created_at`  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_link` (`record_id`,`target_type`,`target_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_target` (`target_type`,`target_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.14 quote 摘抄表（书 / 影视 / 音乐的金句）
CREATE TABLE IF NOT EXISTS `quote` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `media_id`   BIGINT UNSIGNED NOT NULL COMMENT '来源收藏条目',
  `content`    TEXT NOT NULL COMMENT '摘抄内容',
  `position`   VARCHAR(100) DEFAULT '' COMMENT '页码 / 第几集 / 歌词时间，可选',
  `sort`       INT NOT NULL DEFAULT 0,
  `is_deleted` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_media_id` (`media_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.15 template 美化模板表（「我的模板」）
CREATE TABLE IF NOT EXISTS `template` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`      BIGINT UNSIGNED NOT NULL,
  `name`         VARCHAR(50) NOT NULL COMMENT '模板名',
  `type`         VARCHAR(20) NOT NULL COMMENT 'polaroid/film/paper/stamp/sticker/geometric',
  `config`       JSON NOT NULL COMMENT '边框宽度、颜色、滤镜强度、印章位置等参数',
  `preview_path` VARCHAR(512) DEFAULT '' COMMENT '预览小样图路径',
  `is_builtin`   TINYINT(1) NOT NULL DEFAULT 0 COMMENT '0 用户自定义，1 内置模板',
  `is_deleted`   TINYINT(1) NOT NULL DEFAULT 0,
  `created_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4.16 settings 用户设置表（单用户一行，接口层读取时若无则按默认创建，此处不预插）
CREATE TABLE IF NOT EXISTS `settings` (
  `id`                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`             BIGINT UNSIGNED NOT NULL,
  `theme`               VARCHAR(20) NOT NULL DEFAULT 'archive' COMMENT 'archive/cream/minimal/geometric',
  `dark_mode`           VARCHAR(10) NOT NULL DEFAULT 'auto' COMMENT 'light/dark/auto',
  `font_size`           VARCHAR(10) NOT NULL DEFAULT 'normal' COMMENT 'small/normal/large',
  `default_category_id` BIGINT UNSIGNED NULL COMMENT '写记录默认分类',
  `default_visibility`  TINYINT(1) NOT NULL DEFAULT 0,
  `auto_media_record`   TINYINT(1) NOT NULL DEFAULT 1 COMMENT '看完/读完自动在时间线留记录',
  `remind_enabled`      TINYINT(1) NOT NULL DEFAULT 0 COMMENT '连续未记录提醒，默认关',
  `remind_days`         INT NOT NULL DEFAULT 3 COMMENT '连续未记录多少天提醒',
  `last_backup_at`      DATETIME NULL COMMENT '最近一次导出备份时间',
  `updated_at`          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- V1.0 初始化数据
-- 初始账号：admin / admin123（bcrypt 哈希），登录后请立即修改密码
-- ============================================================
INSERT INTO `user` (`username`, `password_hash`, `nickname`, `signature`)
VALUES ('admin', '$2b$12$lVqy3SKJW0Jjcr9E9Xe45O7M/NO7nvAaQQi8otSzIrl7Og1s2LFmC', '我',
        '此站赠予二十一岁的我，用来收纳所有闪光和平凡。');

-- 五个内置分类，颜色取自《界面视觉说明文档》色板
INSERT INTO `category` (`user_id`, `name`, `color`, `sort`) VALUES
(1, '生活', '#626C59', 1),
(1, '学习', '#94A8BE', 2),
(1, '自我', '#A65C41', 3),
(1, '成长', '#B8913C', 4),
(1, '作品', '#8B7355', 5);
