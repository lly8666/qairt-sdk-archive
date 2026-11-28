-- 114: targeted ownership, dated purchasing evidence and salt mass-load references.
PRAGMA foreign_keys=ON;
BEGIN;
INSERT INTO sources VALUES
('S114-01','河南硅烷科技发展股份有限公司2026年日常关联交易预计公告（北交所披露）','https://www.bse.cn/disclosure/2026/2026-01-28/af8163ceaec04ae180fef13540bf63c0.pdf','交易所披露','2026-01-28','第13项河南纽迈特：实际控制人为自然人，住所襄城县循环经济产业集聚区；网页文本可读，PDF截图重定向失败','2026-11-28'),
('S114-02','中信证券关于硅烷科技预计2025年日常关联交易的核查意见','https://xinsanban.eastmoney.com/Article/NoticeContent?id=AN202503201645161307&pageIndex=2','上市披露转载','2025-03-20','第2页河南纽迈特为自然人控制的关联方，支持2025时点','2026-11-28'),
('S114-03','襄城换道领跑跑出200亿元产业集群','https://www.21xc.com/content/202512/08/c535775.html','地方媒体','2025-12-08','报道纽迈特催化剂及园区已建6000吨催化剂产业链；不等于该项目环保验收或分股运行量','2026-11-28'),
('S114-04','中国石油招标中心投标人注册','https://ebidmanage.cnpcbidding.com/bidder/ebid/userRegist/tbidder_regist_new.html','企业官方采购平台',NULL,'集团投标人注册入口；不是具体采购包或厂区联系人','2026-11-28'),
('S114-05','煤化转型材富新生——河南日报许昌报道','https://www.henandaily.cn/news/2026/1119/1267795.html','地方媒体','2026-11-19','报道纽迈特持续开展聚合、加氢催化剂研发及园区产业配套；不证明6000吨线当前工况','2026-11-28');
INSERT INTO site_sources VALUES ('CN0037','S114-01'),('CN0037','S114-02'),('CN0037','S114-03'),('CN0037','S114-05'),('CN0261','S114-04');
INSERT INTO market_entities VALUES
('MO0043','organization','河南纽迈特科技有限公司','河南','许昌','襄城县循环经济产业集聚区','historical','2026-01-28','CN0037','S114-01','第13项关联方','法律主体及住所；不等同工厂验收');
INSERT INTO market_identity_links VALUES
('ML0069','CN0037','MO0043','legal_subject','evidence_linked','2026-01-28','S114-01','第13项关联方','项目关联法人'),
('ML0070','CN0232','MO0003','group_scope','evidence_linked','2025年末','W07S14','2025年报主要控股参股公司情况','母公司披露河北瑞克为控股子公司；不认定厂区采购授权');
INSERT INTO market_ownership_observations VALUES
('OW0030','MO0003','private_controlled','unlisted',NULL,'2025年末','evidence_linked','CN0082','W07S14','年报控股股东及实际控制人章节','自然人共同控制；新三板挂牌非交易所上市'),
('OW0031','MO0004','private_controlled','unknown','MO0003','2025年末','evidence_linked','CN0232','W07S14','年报主要控股参股公司及实际控制人章节','母公司披露控股子公司，结合自然人控制；不推断当期直接持股比例'),
('OW0032','MO0043','private_controlled','unknown',NULL,'2026-01-28','evidence_linked','CN0037','S114-01','第13项；结合S114-02','自然人实际控制，关联销售不等于国资控制或污水采购');
INSERT INTO business_contacts VALUES
('BC114-01','CN0261','中国石油招标中心','external_procurement','集团投标人注册',NULL,'投标人注册','supplier_portal','https://ebidmanage.cnpcbidding.com/bidder/ebid/userRegist/tbidder_regist_new.html','S114-04','投标人注册页',NULL,'2026-11-28','official_publication','集团入口；未核该项目最终招标法人及准入，非具体开放包');
INSERT INTO market_procurement_observations VALUES
('PR0013','CN0261',NULL,'锦西石化项目关联方（最终采购主体待核）','8500t/a项目三效蒸发结晶成套装置','unknown','2026-11-20；预计2027-01','S030-06','月度采购计划转载','预计采购时间不是招标公告或截止时间；未核开放包','核中国石油招标平台正式公告和设计接口'),
('PR0014','CN0261',NULL,'锦西石化项目关联方（最终采购主体待核）','8500t/a项目蒸氨成套装置','unknown','2026-11-20；预计2027-01','S030-07','月度采购计划转载','预计采购时间不是招标公告或截止时间；未核开放包','核蒸氨进料及后续浓缩接口'),
('PR0015','CN0202','MO0021','西南化工（眉山）有限公司','500t/a铜系催化剂扩能技改项目土建工程','solicitation_historical','2026-09-28','S018-008','土建工程招标转载','原500t/a扩能至1400t/a，配套38t/h工艺水循环装置；非当前开放标，非污水处理实量','核施工与水循环EPC接口、后续优化');
INSERT INTO projects VALUES
('P114-01','CN0037','6000t/a系列催化剂产业链','2025地方报道已建产业链；具体验收及运行工况待核','2025-12-08','6000t/a产业链报道','未披露现状分股水量和废水站运行','S114-03');
CREATE TABLE market_salt_load_references (
 water_id TEXT PRIMARY KEY REFERENCES wastewater(water_id),site_id TEXT NOT NULL,source_id TEXT NOT NULL,
 salt_name TEXT NOT NULL,salt_mass_ta REAL NOT NULL,reported_water_mass_ta REAL NOT NULL,
 locator TEXT NOT NULL,boundary TEXT NOT NULL, FOREIGN KEY(site_id,source_id) REFERENCES site_sources(site_id,source_id)
);
INSERT INTO market_salt_load_references VALUES
('W0224','CN0037','W07S02','硝酸钠',19.21,1839.343,'表2.4-4 W3-2','设计源强质量口径，非实测浓度；另含硝酸，不能认定纯盐'),
('W0227','CN0037','W07S02','硝酸钠',2572,21556.1789,'表2.4-4 W7-1','设计源强质量口径，另含铜锌；非实测浓度'),
('W0228','CN0037','W07S02','硝酸钠',73.67,1136.5834,'表2.4-4 镍共沉淀滤洗','设计源强质量口径，含镍；非实测浓度');
CREATE VIEW v_market_salt_load_references AS
 SELECT r.*,1000.0*r.salt_mass_ta/r.reported_water_mass_ta AS kg_per_reported_tonne,w.stream,w.stage
 FROM market_salt_load_references r JOIN wastewater w ON w.water_id=r.water_id AND w.site_id=r.site_id AND w.source_id=r.source_id;
CREATE TABLE market_development_reviews(
 review_id TEXT PRIMARY KEY,site_id TEXT NOT NULL,water_id TEXT NOT NULL REFERENCES wastewater(water_id),source_id TEXT NOT NULL,
 reviewed_on TEXT NOT NULL,topic TEXT NOT NULL,timing_state TEXT NOT NULL,public_reason TEXT NOT NULL,
 next_action TEXT NOT NULL,engineering_questions TEXT NOT NULL,boundary TEXT NOT NULL,
 FOREIGN KEY(site_id,source_id) REFERENCES site_sources(site_id,source_id)
);
INSERT INTO market_development_reviews VALUES
('DR114-01','CN0232','W013-002','W07S11','2026-11-28','硝酸盐混合废水','historical_design','历史资料列UF、ED、RO及三效蒸发组合；2025年报确认控股子公司关系','核当前厂区处理工况及实际采购负责人，比较已有膜和蒸发改造接口','四条分股实际量、盐谱与有机物；ED/RO进出水、蒸发能耗及盐去向','各分股图示年质量不可与系统能力加总；未确认当前设施或供应商'),
('DR114-02','CN0037','W0227','W07S02','2026-11-28','铜锌铝滤洗硝酸钠','operation_unverified','设计源强列硝酸钠2572t/a和废水质量21556.1789t/a；2025-2026地方报道产业活动','核独立生产线是否已投产验收及环保/技术工作渠道；先核高盐分股，不直接承诺回收','原水盐谱、Cu/Zn、pH、COD、实际量；现有RO/MVR运行、危废盐及浓水去向','设计源强不是实量，报告质量比不是体积浓度；无实际吨水成本'),
('DR114-03','CN0202','W0150','S018-007','2026-11-28','水循环EPC后续优化','award_reported','工艺水循环EPC 0747-2660SCCZUP32已有2026年8月中标结果；9月土建招标','不追已中标包，核EPC合作、实际安装阶段及后续运行优化','38t/h装置的实际进料、硝酸钠结晶独立边界、现有工艺与能耗','中标不等于验收，工艺水规模不是实际生产废水量'),
('DR114-04','CN0261','W030-04','S030-06','2026-11-28','蒸发结晶采购计划','planned_unverified','三效蒸发结晶和蒸氨各15m³/h；2026年11月转载预计2027年1月采购','关注集团官方投标入口与正式公告，先核实际设计院/EPC和设备包采购条件','蒸发进料盐谱、钼钒及其他金属、pH、有机物、实际进料、蒸氨后接口、母液与结晶盐去向','未查到对应正式开放招标；仅计划设备规模，不是实际水量');
INSERT INTO search_log VALUES
('L114-01','CN0037','R01','河南纽迈特2026年关联交易控制权、2025-2026产业报道及工作渠道','S114-01','自然人控制；产业报道可见，未找到足以确认厂区直接工作渠道或验收的证据','待新验收/企业主动发布渠道或项目交流','2026-11-28'),
('L114-02','CN0232','R01','瑞克科技2025年报控制权、主要控股子公司情况','W07S14','自然人共同控制母公司，河北为控股子公司；未核当前采购主体','实际采购路径及分股运行参数另核','2026-11-28'),
('L114-03','CN0261','R01','锦西石化8500t/a废催化剂回收项目三效蒸发结晶正式招标、中国石油招标平台','S114-04','检索只见历史计划转载，已核集团投标注册入口；未确认正式开放包','正式招标或设计更新后再核','2026-11-28'),
('L114-04','CN0202','R01','0747-2660SCCZUP32及0747-2660SCCZUP27采购进展','S018-007','水循环EPC中标记录仍可检索，9月土建招标已存；未确认新开放包','安装、验收或新采购包再核','2026-11-28');
COMMIT;
