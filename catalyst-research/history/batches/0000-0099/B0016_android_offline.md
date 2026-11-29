# B0016 — Android离线整系统
- base_head: ef7d6001a72720c62d38c1a32e28969a4f00fb35
- migration: none（117）
- commits: 3fb36b6c03d7f6461610aa364156d5ab748e57c4 Android工程；413b7e63f1db26a611bf3bf6db5cc692f22154e7 修CookieManager Java类冲突及折叠UI。
- Android CI46232334104 success；APK artifact15297849713，37700555 bytes，SHA256 87e7f986e311691a40424dfb77410f1806b9ec5f9d2658b4dbd70fccd0fd7d05，arm64-v8a/x86_64，APK v2验证。117内置库与前版121表/视图逻辑全相同，integrity ok/FK0。121对象首行可读，备份恢复与本地客户标签等后端通过。
- 打包UI预览artifact15297989170；本地Chromium离线DOM以真实后端响应的fetch适配进行393/760 viewport测试，筛选29硝酸钠、保持选中、单/双栏、全标签/资料分页/技术/项目通过；不等于Android WebView或荣耀真机验收。直接本地URL被浏览器管理策略禁止。
- 公开APK只含公开事实与通用代码，不预置私有项目。既有内部工作区副本导入后端测试通过。debug签名，未来升级需备份及稳定签名。
