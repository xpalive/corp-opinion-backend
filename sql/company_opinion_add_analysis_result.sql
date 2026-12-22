-- 企业舆情详情表新增分析结果字段（幂等）
ALTER TABLE opinion_result_detail
  ADD COLUMN IF NOT EXISTS analysis_result TEXT;
