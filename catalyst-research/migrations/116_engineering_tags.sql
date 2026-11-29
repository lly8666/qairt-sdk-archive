-- 116: practical engineering/commercial tags, additive to 115.
PRAGMA foreign_keys=ON;
BEGIN;
-- Keep tonnes and cubic metres separate. Rate conversion is nominal daily equivalent, not actual daily flow.
CREATE VIEW v_market_tag_scale AS
SELECT a.*, CASE WHEN replace(flow_unit,'³','3') IN ('m3/a','m3/d','m3/h') THEN 'm³' WHEN flow_unit IN ('t/a','t/d','t/h','吨/年') THEN '吨' END AS amount_unit,
CASE WHEN replace(flow_unit,'³','3') IN ('m3/a','t/a','吨/年') THEN flow/365.0 WHEN replace(flow_unit,'³','3') IN ('m3/h','t/h') THEN flow*24.0 ELSE flow END AS daily_equivalent,
CASE WHEN stream LIKE '%全厂%' OR stream LIKE '%总排%' OR stream LIKE '%共享%' OR stream LIKE '%污水站%' OR stream LIKE '%系统%' OR stream LIKE '%合计%' OR stream LIKE '%总量%' OR stream LIKE '%综合站%' OR stream LIKE '%处理站%' OR stream LIKE '%总废水%' THEN '系统/汇总' WHEN stream LIKE '%生活%' OR stream LIKE '%雨水%' OR stream LIKE '%锅炉%' OR stream LIKE '%循环水排污%' OR stream LIKE '%纯水制备%' THEN '配套排水' ELSE '分股/单元' END AS tag_scope
FROM v_water_quantity_basis_audit a WHERE flow>0 AND replace(flow_unit,'³','3') IN ('m3/a','m3/d','m3/h','t/a','t/d','t/h','吨/年') AND quantity_class IN ('actual_or_monitoring_candidate','capacity_or_storage','design_or_estimate','unclassified_numeric');
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason,matched_text)
SELECT site_id,water_id,'水量级别',tag_scope||'·'||CASE WHEN daily_equivalent<10 THEN '小量（<10/日）' WHEN daily_equivalent<100 THEN '中小量（10–100/日）' WHEN daily_equivalent<500 THEN '中量（100–500/日）' WHEN daily_equivalent<2000 THEN '大量（500–2000/日）' ELSE '超大量（≥2000/日）' END,'资料支持',source_id,water_id,'按原单位日等效分档；小时按24小时、年按365日，仅用于筛选，不是运行量',flow||' '||flow_unit||' / '||amount_unit||'/日等效 '||round(daily_equivalent,2)||' / '||quantity_class FROM v_market_tag_scale;
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason,matched_text)
SELECT site_id,water_id,'水量级别',CASE quantity_class WHEN 'actual_or_monitoring_candidate' THEN '实际/监测水量参考' WHEN 'capacity_or_storage' THEN '设计设施能力参考' WHEN 'design_or_estimate' THEN '设计/估算水量参考' ELSE '其他报告量参考' END,'资料支持',source_id,water_id,'原量口径',flow||' '||flow_unit FROM v_market_tag_scale;
-- All enterprises get a useful qualitative scale expectation if no production rate is available.
INSERT INTO market_tag_assignments(site_id,tag_group,tag_name,basis,reference_id,reason)
SELECT s.site_id,'水量级别',CASE WHEN EXISTS(SELECT 1 FROM v_market_subject_tags t WHERE t.site_id=s.site_id AND t.tag_group='产品工艺' AND t.tag_name IN ('分子筛/载体合成','金属盐制备/共沉淀','煤化工/无机催化')) THEN '中量及以上生产水候选' WHEN EXISTS(SELECT 1 FROM v_market_subject_tags t WHERE t.site_id=s.site_id AND t.tag_group='产品工艺' AND t.tag_name IN ('贵金属催化/湿法精炼','有机合成/配体催化')) THEN '小量高价值分股候选' ELSE '中小量清洗/分质候选' END,'工艺推测',s.site_id,'按产品路线推测适合先调查的水量级别，不填写假数值'
FROM sites s WHERE NOT EXISTS(SELECT 1 FROM v_market_tag_scale a WHERE a.site_id=s.site_id AND a.tag_scope='分股/单元');
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason)
SELECT site_id,water_id,'运行形态',CASE WHEN stream LIKE '%间歇%' OR flow_basis LIKE '%间歇%' OR notes LIKE '%间歇%' OR flow_basis LIKE '%批次%' OR stream LIKE '%批次%' THEN '间歇/批次' ELSE '连续排水参考' END,'资料支持',source_id,water_id,'原记录明确描述运行方式' FROM wastewater
WHERE stream LIKE '%间歇%' OR flow_basis LIKE '%间歇%' OR notes LIKE '%间歇%' OR flow_basis LIKE '%批次%' OR stream LIKE '%批次%' OR stream LIKE '%连续%' OR flow_basis LIKE '%连续%';
INSERT INTO market_tag_assignments(site_id,tag_group,tag_name,basis,reference_id,reason)
SELECT site_id,'运行形态',CASE WHEN tag_name IN ('金属盐制备/共沉淀','贵金属催化/湿法精炼','有机合成/配体催化','废催化剂回收/再生','SCR催化剂制造/再生','载体涂覆/装配') THEN '批次/波动候选' ELSE '连续或周期生产候选' END,'工艺推测',site_id,'典型工艺运行方式，实际生产节拍另核' FROM v_market_subject_tags WHERE tag_group='产品工艺' AND tag_name IN ('金属盐制备/共沉淀','贵金属催化/湿法精炼','有机合成/配体催化','废催化剂回收/再生','SCR催化剂制造/再生','载体涂覆/装配','分子筛/载体合成','煤化工/无机催化');
-- concentration screening ranges are working bins, not company limits or discharge standards.
CREATE VIEW v_market_tag_concentrations AS
SELECT m.*,CASE WHEN lower(metric) IN ('tds','全盐量','盐分','溶解性总固体','总溶解性固体','可溶性总固体','溶解性固体') THEN '盐度' WHEN lower(metric) IN ('cod','codcr','化学需氧量') THEN 'COD' WHEN lower(metric) IN ('氨氮','nh3-n','nh₃-n') THEN '氨氮' WHEN metric IN ('总镍','总铜','总锌','总钒','总钼','总钴','总铬','总铅','总镉','总铝','六价铬') THEN '金属' WHEN metric IN ('SS','悬浮物') THEN 'SS' END AS indicator,
value_num*CASE replace(unit,'μ','µ') WHEN 'g/L' THEN 1000 WHEN 'µg/L' THEN 0.001 ELSE 1 END AS mg_l,
CASE WHEN point LIKE '%浓水%' OR point LIKE '%浓液%' OR point LIKE '%母液%' THEN '浓液' WHEN point LIKE '%进水%' OR point LIKE '%原水%' OR point='产生' OR point=w.stream THEN '进水/产生' ELSE '其他测点' END AS measurement_scope
FROM water_metrics m JOIN wastewater w USING(water_id,site_id)
WHERE m.value_num>=0 AND replace(m.unit,'μ','µ') IN ('mg/L','g/L','µg/L') AND coalesce(m.result_kind,'') NOT LIKE '%限值%' AND coalesce(m.result_kind,'') NOT LIKE '%标准%' AND coalesce(m.result_kind,'') NOT LIKE '%上限%' AND coalesce(m.result_kind,'') NOT LIKE '%控制值%' AND coalesce(m.result_kind,'') NOT LIKE '%目标%' AND coalesce(m.result_kind,'') NOT LIKE '%去除率%' AND coalesce(m.result_kind,'') NOT LIKE '%负荷%' AND coalesce(m.value_text,'') NOT LIKE '%未检出%' AND coalesce(m.value_text,'') NOT LIKE '%<%';
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason,matched_text)
SELECT site_id,water_id,'浓度区间',measurement_scope||'·'||CASE indicator WHEN '盐度' THEN CASE WHEN mg_l<1000 THEN '低盐<1g/L' WHEN mg_l<10000 THEN '中盐1–10g/L' WHEN mg_l<50000 THEN '高盐10–50g/L' WHEN mg_l<100000 THEN '很高盐50–100g/L' ELSE '超高盐≥100g/L' END WHEN 'COD' THEN CASE WHEN mg_l<500 THEN 'COD<500mg/L' WHEN mg_l<2000 THEN 'COD500–2000mg/L' WHEN mg_l<10000 THEN 'COD2000–10000mg/L' ELSE 'COD≥10000mg/L' END WHEN '氨氮' THEN CASE WHEN mg_l<50 THEN '氨氮<50mg/L' WHEN mg_l<200 THEN '氨氮50–200mg/L' WHEN mg_l<1000 THEN '氨氮200–1000mg/L' ELSE '氨氮≥1000mg/L' END WHEN '金属' THEN CASE WHEN mg_l<1 THEN '金属<1mg/L' WHEN mg_l<50 THEN '金属1–50mg/L' WHEN mg_l<500 THEN '金属50–500mg/L' ELSE '金属≥500mg/L' END ELSE CASE WHEN mg_l<100 THEN 'SS<100mg/L' WHEN mg_l<1000 THEN 'SS100–1000mg/L' ELSE 'SS≥1000mg/L' END END,'资料支持',source_id,metric_id,'公开测点浓度分档；原始时期/设计或实测见指标',metric||' '||value_num||' '||unit||' / '||point||' / '||result_kind FROM v_market_tag_concentrations
WHERE indicator IS NOT NULL AND measurement_scope IN ('进水/产生','浓液') AND (point IS NULL OR (point NOT LIKE '%出水%' AND point NOT LIKE '%排口%' AND point NOT LIKE '%排放%' AND point NOT LIKE '%产水%' AND point NOT LIKE '%接管%'));
-- Simple derived mappings retain the label basis. Inferred concentration descriptors never assert a numeric range.
CREATE TABLE market_tag_extension_rules(tag_group TEXT,tag_name TEXT,new_group TEXT,new_name TEXT,reason TEXT,force_inferred INTEGER DEFAULT 0,PRIMARY KEY(tag_group,tag_name,new_group,new_name));
INSERT INTO market_tag_extension_rules VALUES
('水样类型','高盐废水','浓度区间','高盐浓缩候选（未定量）','按高盐文字/工艺推测筛选，不预设浓度',1),
('水样类型','母液/浓液','浓度区间','高浓母液候选（未定量）','母液或浓液优先核高浓度',1),
('水样类型','含氨氮废水','浓度区间','含氨浓度待定候选','工艺或文字含氨，不推断精确浓度',1),
('水样类型','有机废水','浓度区间','有机负荷候选（未定量）','有机物路线优先核COD/溶剂',1),
('水样类型','含金属废水','浓度区间','含金属浓度待定候选','优先核金属种类、形态和含量',1),
('水样类型','高盐废水','技术难点','渗透压/高盐浓缩','高盐浓缩需要核盐谱及压力',1),
('水样类型','含氨氮废水','技术难点','氨氮截留/游离氨','含氨水核pH和氨形态',1),
('水样类型','有机废水','技术难点','有机污染/溶剂相容性','有机物及溶剂可能影响膜',1),
('水样类型','含金属废水','技术难点','金属杂质/选择性','金属形态及杂质影响回收',1),
('水样类型','悬浮物/浆料废水','技术难点','悬浮物/胶体堵塞','先核颗粒和胶体',1),
('水样类型','酸性废水','技术难点','酸性工况/耐腐蚀','酸性工况核材料适用性',1),
('水样类型','碱性废水','技术难点','碱性工况/耐碱','碱性工况核膜相容性',1),
('水样类型','含氟废水','技术难点','氟盐/腐蚀与相容性','含氟工况核材料与沉淀',1),
('水样类型','含油废水','技术难点','油污染/乳化','先核油形态及破乳',1),
('污染物','硬度/钙镁','技术难点','硬度结垢','钙镁与结垢风险',1),
('污染物','硅','技术难点','硅垢/胶体硅','含硅工况核硅形态',1),
('盐种','硫酸盐','技术难点','硫酸盐结垢候选','有钙钡等共存才确认结垢',1),
('盐种','混合盐','技术难点','混合盐分离/纯度','混合盐需核资源化价值',1),
('现有工艺','MVR','经济价值','MVR能耗替代候选','存在蒸发设备，实际节约待比较',1),
('现有工艺','多效蒸发','经济价值','蒸汽费用替代候选','现有蒸发蒸汽费用候选',1),
('现有工艺','蒸发结晶','经济价值','蒸发负荷降低候选','膜预浓缩减蒸发量候选',1),
('现有工艺','废液外委','经济价值','委外减量价值候选','按废液实际单价和残液去向比较',1),
('推广方向','现有膜升级','经济价值','膜耗材/清洗降本候选','现有膜运行费用候选',1),
('推广方向','原料资源回收','经济价值','原料回收价值候选','实际产品纯度及销路待核',1),
('推广方向','金属资源回收','经济价值','金属回收价值候选','金属含量及回收净收益待核',1),
('推广方向','产水回用','经济价值','生产补水替代候选','实际回用量和水价待核',1),
('水样类型','清洗/滤洗废水','改造方式','分质收集/清洗水回用','优先独立清洗及滤洗水',1),
('现有工艺','蒸发结晶','改造方式','蒸发前旁路膜预浓缩','保留既有蒸发及浓水接口候选',1),
('推广方向','现有膜升级','改造方式','原膜系统局部升级','保留可用设备，核原系统边界',1),
('现有工艺','废液外委','改造方式','厂内减量＋残液外委','保留合规处置路径候选',1),
('现有工艺','沉淀/预处理','改造方式','利用已有预处理','核现有设施负荷及出水',1),
('商务条件','扩建/技改项目','改造方式','新建/扩建同步设计','历史项目时机，核当前状态',1),
('盐种','硝酸钠','推广阶段','同类盐水优先推广调查','同盐种仅是业务优先线索',1),
('推广方向','蒸发负荷替代','推广阶段','现有工艺降本优先调查','蒸发前膜浓缩候选，非已适配',1),
('推广方向','现有膜升级','推广阶段','已有膜升级推广调查','已有设施可做技术交流',1),
('推广方向','废液减量降本','推广阶段','现有工艺降本优先调查','外委减量候选',1),
('技术难点','金属杂质/选择性','推广阶段','组合工艺推广调查','含金属可能需要分质及预处理',1),
('技术难点','有机污染/溶剂相容性','推广阶段','小试后推广调查','有机体系需相容性和污染试验',1),
('技术难点','混合盐分离/纯度','推广阶段','技术演进方向调查','复杂盐种需对照公司当前能力',1),
('技术难点','氨氮截留/游离氨','推广阶段','组合工艺推广调查','氨氮和盐分联合处理候选',1),
('技术难点','氟盐/腐蚀与相容性','推广阶段','小试后推广调查','含氟工况材料适用性先验证',1),
('技术难点','渗透压/高盐浓缩','推广阶段','技术演进方向调查','高盐技术边界和浓缩倍率研究',1);
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason)
SELECT DISTINCT a.site_id,a.water_id,r.new_group,r.new_name,CASE WHEN r.force_inferred THEN '工艺推测' ELSE a.basis END,a.source_id,a.reference_id,r.reason
FROM market_tag_assignments a JOIN market_tag_extension_rules r USING(tag_group,tag_name) WHERE r.tag_group<>'技术难点';
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason)
SELECT DISTINCT a.site_id,a.water_id,r.new_group,r.new_name,'工艺推测',a.source_id,a.reference_id,r.reason FROM market_tag_assignments a JOIN market_tag_extension_rules r USING(tag_group,tag_name) WHERE r.tag_group='技术难点';
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason,matched_text)
SELECT site_id,water_id,'经济价值',CASE WHEN economics_group='operating_reference' AND unit LIKE '元/%' THEN '有单位运行费用参考' WHEN economics_group='investment_reference' THEN '有工程投资参考' WHEN economics_group='benefit_reference' THEN '有收益参考' ELSE '有其他经济资料' END,'资料支持',source_id,cost_id,'历史/估算等原费用口径，不直接作现状成本',item||' '||value||' '||unit||' / '||period FROM v_workbench_economics WHERE value IS NOT NULL;
-- Detect co-occurrence only on the same wastewater record.
INSERT INTO market_tag_assignments(site_id,water_id,tag_group,tag_name,basis,source_id,reference_id,reason)
SELECT w.site_id,w.water_id,'技术难点','同股高盐＋氨氮','资料支持',w.source_id,w.water_id,'同原始流股有两类文字/数值证据，非同日实测' FROM wastewater w WHERE EXISTS(SELECT 1 FROM v_market_stream_tags t WHERE t.water_id=w.water_id AND t.tag_name='高盐废水') AND EXISTS(SELECT 1 FROM v_market_stream_tags t WHERE t.water_id=w.water_id AND t.tag_name='含氨氮废水')
UNION ALL SELECT w.site_id,w.water_id,'技术难点','同股高盐＋金属','资料支持',w.source_id,w.water_id,'同原始流股有两类证据' FROM wastewater w WHERE EXISTS(SELECT 1 FROM v_market_stream_tags t WHERE t.water_id=w.water_id AND t.tag_name='高盐废水') AND EXISTS(SELECT 1 FROM v_market_stream_tags t WHERE t.water_id=w.water_id AND t.tag_name='含金属废水')
UNION ALL SELECT w.site_id,w.water_id,'技术难点','同股高盐＋有机物','资料支持',w.source_id,w.water_id,'同原始流股有两类证据' FROM wastewater w WHERE EXISTS(SELECT 1 FROM v_market_stream_tags t WHERE t.water_id=w.water_id AND t.tag_name='高盐废水') AND EXISTS(SELECT 1 FROM v_market_stream_tags t WHERE t.water_id=w.water_id AND t.tag_name='有机废水');
-- Every site has a stage label, and an actionable next step rather than blank.
INSERT INTO market_tag_assignments(site_id,tag_group,tag_name,basis,reference_id,reason)
SELECT site_id,'推广阶段','按典型工艺开展需求调查','工艺推测',site_id,'按产品及水样标签联系，核实际湿法环节' FROM sites s WHERE NOT EXISTS(SELECT 1 FROM market_tag_assignments a WHERE a.site_id=s.site_id AND a.tag_group='推广阶段');
COMMIT;
