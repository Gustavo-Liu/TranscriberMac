# 用 Automator 运行 LocalTranscribe

按以下步骤创建可双击启动的 **LocalTranscribe.app**：

## 步骤

1. **打开 Automator**
   - 打开「启动台」或 Spotlight，搜索并打开 **Automator**

2. **新建应用程序**
   - 菜单栏：**文件 → 新建**
   - 选择 **应用程序**，点击「选取」

3. **添加「运行 Shell 脚本」**
   - 在左侧搜索框输入 `shell`
   - 双击 **「运行 Shell 脚本」** 添加到右侧工作区

4. **填写脚本**
   - 将「传递输入」改为 **「作为自变量」**（或保持「至 stdin」均可）
   - 在脚本框中粘贴：

   ```bash
   cd /Users/liuyingte/Desktop/LocalTranscribe && python3 main.py
   ```

5. **保存应用**
   - 菜单栏：**文件 → 存储**
   - 名称：`LocalTranscribe`
   - 位置：建议选 **桌面** 或 **应用程序** 文件夹
   - 文件格式：**应用程序**
   - 点击「存储」

6. **首次运行**
   - 双击 `LocalTranscribe.app` 启动
   - 若提示「无法打开，因为无法验证开发者」，请：
     - 右键点击应用 → **打开** → 再次确认打开

## 开机自启动（可选）

1. 打开 **系统设置 → 通用 → 登录项**
2. 点击 **+**，选择 `LocalTranscribe.app`
3. 勾选该应用，下次登录时会自动启动

## 注意事项

- **辅助功能权限**：首次运行需在 **系统设置 → 隐私与安全性 → 辅助功能** 中为 `LocalTranscribe`（或 `Python`）授权，否则全局快捷键可能无效
- 启动后菜单栏会出现 LocalTranscribe 图标，按 **Ctrl+Option+M**（或你在 config.json 中配置的快捷键）开始录音转写
