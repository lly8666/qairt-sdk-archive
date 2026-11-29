# 当前状态（滚动覆盖，勿追加历史）
- batch: B0016
- next_batch: B0017
- migration: 117
- batch_log: history/batches/0000-0099/B0016_android_offline.md
- phase: 离线Android App / 折叠屏市场工作台
- data_verified_head: 413b7e63f1db26a611bf3bf6db5cc692f22154e7
- updated_on: 2026-11-29

## 本轮
按用户要求制作全系统离线APK，不扩展标签/数据。android/ 使用Chaquopy内置Python3.11及既有工作台全功能，117库、手机私有工作区、会话回环HTTP；五入口首页/市场/技术/项目/资料；默认全标签来源、多标签、同股、分页列表、600px单/双栏、客户全标签和全部原始资料，121表/视图分页查询。Android专用CI46232334104 success，debug v2签名通过；实际APK artifact15297849713，37700555 bytes，SHA256 87e7f986e311691a40424dfb77410f1806b9ec5f9d2658b4dbd70fccd0fd7d05。内置库6ac4471434d49405f696244fd8b54d381e1dbd447244e7c75300fab38b630728，integrity ok/FK0；与117基线121对象逐行/重数一致（SQLite物理文件不同）。实际打包UI与预览一致，121对象首行读取全部成功；393x852与760x850离线Chromium DOM测试以实际后端响应适配fetch，筛选、折叠宽度变化、客户详情、全部标签、分页及技术/项目入口通过，无JS异常。真实Android WebView安装及荣耀Magic V6真机折叠未验收；本地浏览器直接导航受管理策略阻止。实际私有工作区导入在同后端测试通过，真实内部关系不在公开APK。调试签名仅试用，升级前备份。历史数据未变。
## B0017
先以用户真机试用反馈修实际问题。不要擅自增功能。正式内部长期发布需要稳定私有签名，不能公开私钥；内部客户与成本只导入私有工作区。
