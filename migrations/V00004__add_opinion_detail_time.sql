-- 企业舆情结果详情表增加创建时间和 AI 分析时间

ALTER TABLE opinion_result_detail
  ADD COLUMN IF NOT EXISTS create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  ADD COLUMN IF NOT EXISTS analysis_time TIMESTAMPTZ;
