-- 企业舆情详情表新增处理状态字段（幂等）
-- 0：未处理；1：AI 处理；2：人员处理
ALTER TABLE opinion_result_detail
  ADD COLUMN IF NOT EXISTS process_status INTEGER NOT NULL DEFAULT 0;
