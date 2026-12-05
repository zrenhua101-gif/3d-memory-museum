3D 记忆馆 (3D Memory Museum) — 便携版
================================================
Windows 10 / 11 · 无需安装 · 无需 Visual C++ 运行库

■ 最快打开方式
  1. 先把整个 ZIP 完整解压到一个文件夹
     （不要在压缩软件里直接双击运行）。
  2. 双击 play.bat。
     - 64 位 Windows：自动运行 museum.exe
     - 32 位 Windows：自动运行 museum_x86.exe
     也可以直接双击 museum.exe 或 museum_x86.exe。
  3. 进入展厅后：单击展品查看信息，1~6 切换视角，F12 截图，ESC 退出。

■ 操作
  W A S D / 方向键   前后左右移动
  鼠标左键单击        选中展品：显示信息卡，相机移近，灯光聚焦
  鼠标左键拖动        转动视角
  鼠标滚轮            缩放
  E / 左Shift         上升
  Q / 左Ctrl          下降
  Tab                 加速移动
  1 ~ 6               6 个预设视角（会退出聚焦）
  R / 空格            暂停 / 继续展品自动旋转
  L / 左Alt           开 / 关射灯
  F12 / F             截图（screenshots\photo_XX.png + .bmp）
  ESC                 先退出聚焦；再按一次退出程序

■ 展品信息与聚焦
  单击任意展品或展台：
    - 左上角出现展品名称、年代和一段简要说明（信息卡文字为韩文，字体 Malgun Gothic）；
    - 相机在约 0.85 秒内自动移近，取三分之四视角；
    - 其他射灯变暗，该展品的射灯变亮、变窄，展台顶面出现金色光环；
    - 展品本体略微提亮，从背景中凸显出来。
  点击空白处、再次点击同一展品，或按 ESC：退出聚焦，相机回到原来的视角。

■ 打不开时（按顺序排查）
  1) 蓝色窗口 "Windows 已保护你的电脑"
     → 点 "更多信息" → "仍要运行"。
     这是未签名 exe 的 SmartScreen 提示，不是病毒。
  2) 杀毒软件报毒 / 文件突然消失
     → 在杀毒软件中恢复并加入信任；或解压前暂时关闭实时防护。
  3) 提示 "找不到 VCRUNTIME140D.dll / MSVCP140D.dll / ucrtbased.dll"
     → 你运行的是 Visual Studio 的 Debug 版本
       （x64\Debug\museum.exe）。请改成本文件夹里的 museum.exe
       （已静态链接，64 位 Windows 10/11 可直接运行）。
  4) 提示 "无法运行 / 不是有效的 Win32 应用程序"
     → 你的系统是 32 位，请双击 museum_x86.exe。
  5) 提示 "OpenGL context creation failed"
     → 更新显卡驱动；不要用远程桌面或没有 OpenGL 的虚拟机。
  6) 双击完全没反应
     → 确认已完整解压；把文件夹放到 D:\3D_Memory_Museum 这类
       纯英文路径再试；任务管理器里看有没有 museum.exe；
       仍不行就试 museum_x86.exe。
  7) 还是打不开
     → 把报错窗口截图发给制作者，并注明 Windows 版本（32/64 位）。
     → 如果是 Mac / 手机 / 平板，不能直接运行 Windows exe，需要 Windows 电脑或虚拟机。

■ 文件说明
  museum.exe         64 位主程序（推荐）
  museum_x86.exe     32 位备用程序
  play.bat           自动选择 32/64 位并启动
  models\            24 个 OBJ 模型（程序会自动创建/读取）
  screenshots\       截图输出目录
  PREVIEW.jpg        展厅预览
  PREVIEW_6views.jpg 6 个预设视角预览

■ 说明
  这是可执行版，不需要 Visual Studio。
  源码版请使用 museum.cpp / museum.sln。
================================================
