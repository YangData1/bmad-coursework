---
title: "跨课题组服务器资源使用登记与协调系统：视觉设计"
name: "跨课题组服务器资源使用登记与协调系统"
description: "深蓝背景、蓝紫主操作，完整文字入口和清楚状态，服务人工计划登记与联系查找。"
status: final
created: 2026-11-21
updated: 2026-11-21
sources:
  - ../../prds/prd-软件工程项目-2026-11-20/prd.md
  - ../../prds/prd-软件工程项目-2026-11-20/addendum.md
  - ../../prds/prd-软件工程项目-2026-11-20/.memlog.md
  - ../../../../decision-log.md
  - .memlog.md
colors:
  background: '#101624'
  navigation: '#151D2E'
  surface: '#192338'
  raised: '#202D45'
  border: '#354560'
  input-border: '#7386A6'
  text: '#F1F5FC'
  muted: '#B5C1D7'
  primary: '#B4B9FF'
  primary-text: '#171B42'
  selected: '#2B355C'
  notice: '#1E3046'
  notice-text: '#BBDDF6'
  warning: '#FFD28A'
  warning-surface: '#493A28'
  danger: '#FFB4BD'
  success: '#A2DEC8'
typography:
  title:
    fontFamily: 'Microsoft YaHei UI, Microsoft YaHei, system-ui, sans-serif'
    fontSize: 27px
    fontWeight: '600'
    lineHeight: '1.4'
  section:
    fontFamily: 'Microsoft YaHei UI, Microsoft YaHei, system-ui, sans-serif'
    fontSize: 18px
    fontWeight: '600'
    lineHeight: '1.5'
  body:
    fontFamily: 'Microsoft YaHei UI, Microsoft YaHei, system-ui, sans-serif'
    fontSize: 15px
    fontWeight: '400'
    lineHeight: '1.6'
  small:
    fontFamily: 'Microsoft YaHei UI, Microsoft YaHei, system-ui, sans-serif'
    fontSize: 13px
    fontWeight: '400'
    lineHeight: '1.6'
  caption:
    fontFamily: 'Microsoft YaHei UI, Microsoft YaHei, system-ui, sans-serif'
    fontSize: 12px
    fontWeight: '400'
    lineHeight: '1.6'
  value:
    fontFamily: 'Microsoft YaHei UI, Microsoft YaHei, system-ui, sans-serif'
    fontSize: 25px
    fontWeight: '600'
    lineHeight: '1.5'
rounded:
  sm: 6px
  md: 8px
  lg: 10px
  dialog: 12px
spacing:
  unit: 4px
  compact: 8px
  control-gap: 12px
  group: 16px
  panel-padding: 20px
  section: 24px
  page-padding: 28px
  sidebar-width: 202px
  control-height: 44px
  dialog-width: 520px
components:
  navigation:
    background: '{colors.navigation}'
    selected: '{colors.selected}'
    active-indicator: '{colors.primary}'
    width: '{spacing.sidebar-width}'
  panel:
    background: '{colors.surface}'
    border: '{colors.border}'
    radius: '{rounded.lg}'
    padding: '{spacing.panel-padding}'
  button:
    background: '{colors.primary}'
    foreground: '{colors.primary-text}'
    minHeight: '{spacing.control-height}'
    radius: '{rounded.md}'
  input:
    background: '{colors.background}'
    foreground: '{colors.text}'
    border: '{colors.input-border}'
    focus: '{colors.primary}'
    minHeight: '{spacing.control-height}'
    radius: '{rounded.md}'
  table:
    header: '{colors.raised}'
    background: '{colors.surface}'
    border: '{colors.border}'
    fontSize: '{typography.small.fontSize}'
  notice:
    background: '{colors.notice}'
    foreground: '{colors.notice-text}'
    radius: '{rounded.md}'
  status:
    background: '{colors.raised}'
    foreground: '{colors.muted}'
    radius: '{rounded.sm}'
  dialog:
    background: '{colors.surface}'
    foreground: '{colors.text}'
    width: '{spacing.dialog-width}'
    radius: '{rounded.dialog}'
---

# 跨课题组服务器资源使用登记与协调系统：视觉设计

依据D-063视觉目标、D-064所选A配色及D-065所接受布局，形成单人项目共用视觉规则；D-066补充两页参考及三项顺序文档检查已完成，见[检查报告](validation-report.md)。颜色和排布来自选定静态示意；字号、圆角、间距等是从示意提炼的常规实现参数，不冒称用户逐项选择过数值。行为见[EXPERIENCE.md](EXPERIENCE.md)。文档定稿不代表原型或用户测试通过，事后验证：待验证。

## Brand & Style（整体观感）

D-063明确三个目标：用户能看清功能在哪里、UI与配色好看且观感愉悦、背景偏深。D-064选择深蓝背景与蓝紫主操作；D-065接受固定左侧完整文字导航，以及服务器详情中本人登记前置的布局。用内容、文字层级和主按钮引导，不以装饰替代功能入口。

系统继续展示人工计划，不将深色界面或状态色做成实时监控与资源可用保证。页面齐全按EXPERIENCE.md及权限提供，不借视觉简化删除能力。参考：[选定服务器详情](mockups/server-detail.html)、[PNG](mockups/server-detail.png)。未选的B保存在过程文件中，不作为当前规则。

## Colors（颜色）

| 颜色角色 | 用途 |
| --- | --- |
| `{colors.background}`、`{colors.navigation}`、`{colors.surface}`、`{colors.raised}` | 页面、导航、内容卡片、表头/次级控件四级深色表面 |
| `{colors.text}`、`{colors.muted}` | 正文与辅助文字；不得用更暗文字隐藏必要说明 |
| `{colors.primary}`、`{colors.primary-text}`、`{colors.selected}` | 主要动作、可点击邮箱/链接、焦点和当前导航；每个处理区域突出一个主要提交动作 |
| `{colors.border}`、`{colors.input-border}` | 普通结构分隔、需要识别边界的输入控件；不能只用低对比卡片分隔线标识输入边界 |
| `{colors.notice}`、`{colors.notice-text}` | 人工计划边界、加载/失败等说明；内容靠文字准确表达 |
| `{colors.warning}`、`{colors.warning-surface}` | 预计已过等需注意状态；过期不等于真实仍在运行 |
| `{colors.danger}` | 字段错误、结束/撤销/停用相关动作；同时写出对象及动作名称 |
| `{colors.success}` | 明确保存成功等结果；不用于标记服务器空闲或可保证使用 |

普通文字目标对比至少4.5:1，输入边界、焦点等必要控件识别至少3:1。选定示意已检查的六组文字对比为7.73至16.53:1；补充输入边界与卡片背景约4.25:1。该局部静态检查不等于完整无障碍验收通过。

## Typography（字体）

使用系统中文无衬线字体栈，不引入下载字体。页面标题用`{typography.title.fontSize}`，分区标题用`{typography.section.fontSize}`，正文用`{typography.body.fontSize}`，表格/辅助信息用`{typography.small.fontSize}`，仅次要注释用`{typography.caption.fontSize}`；本人预计时间可用`{typography.value.fontSize}`。

不缩小重要提示来塞满一屏。长服务器完整名、邮箱和账号允许换行或完整滚动查看，日期和计划状态保留可识别含义；不能靠悬停才看见完整身份。

## Layout & Spacing（布局与间距）

电脑页面使用完整文字左导航，参考宽度`{spacing.sidebar-width}`；顶部保留产品名称及当前身份摘要。有效成员导航包含服务器列表、账号查找、我的账号、成员资格；管理员及主管理员额外显示统一管理入口。无有效资格者只显示本人事务入口，不先加载共享内容。

服务器详情顺序：返回列表、完整服务器名与清单状态、人工计划提示、我的登记及操作、各成员未结束登记。本人操作始终对应当前服务器。管理主页面是独立选择页，进入三个独立分类页后对象同页处理，不改变已确认页面层级。

D-066补充参考：[管理主页面HTML](mockups/management-home.html)、[PNG](mockups/management-home.png)使用主管理员示例，普通管理员只显示成员与服务器入口；[成员资格页HTML](mockups/membership.html)、[PNG](mockups/membership.png)展示未通过后的补正表单与下一步说明。两页使用已选规则，未获资格者的导航只保留本人事务。

采用4px基本节奏：控件之间约`{spacing.control-gap}`，内容组约`{spacing.group}`，卡片内边距`{spacing.panel-padding}`，主要区块间`{spacing.section}`，页面内边距`{spacing.page-padding}`。按钮/输入框高度至少`{spacing.control-height}`。窄电脑窗口保留文字入口，允许分区上下排列和表格区域横向滚动；不因宽表让整页与主要操作失去定位，不另承诺一套手机界面。

## Elevation & Depth（层次）

页面与卡片靠深色表面和细分隔线区分。普通内容不加漂浮动画；小弹窗使用半透明遮罩及一层阴影突出当前任务，背景失去操作焦点。暂不引入装饰性图片、渐变或额外视觉素材。

## Shapes（形状）

状态标签使用`{rounded.sm}`，按钮/输入/提示使用`{rounded.md}`，内容卡片使用`{rounded.lg}`，弹窗使用`{rounded.dialog}`。同类控件复用圆角和高度，避免每页单独定制。

## Components（共用组件）

| 组件名 | 视觉规则 |
| --- | --- |
| navigation（导航） | 深色导航底、完整文字；当前入口用selected底及primary指示，不只用同样的小图标区分功能。详情页沿父级服务器列表高亮 |
| panel（内容卡片） | surface底、border细线、统一内边距和分区标题。本人登记优先，处理区始终显示当前目标 |
| button（按钮） | 主要动作用primary底与primary-text；次要动作用raised底或轮廓；结束/撤销/停用用danger文字与可识别边界。hover/focus加明确轮廓，不移动布局；提交中保持宽度并写处理中，禁用不只改颜色 |
| input（表单输入） | 背景、文字、边界沿对应tokens；标签在字段旁持续可见，焦点用2px primary外框和3px间隔；错误用danger边界及文字说明，不能只靠占位字或颜色 |
| table（信息表） | raised表头、surface内容、border分行；正文不低于small字号，长内容换行。本人条目有“我”文字，其他成员无编辑控件 |
| notice（页内提示） | notice底与notice-text，配明确结果和下一步；验证码、加载/失败等共用，字段错误在就近位置；不要把普通提示也做成遮挡窗口 |
| status（状态标签） | 中性标签默认；预计已过使用warning文字和warning-surface底，无法预计保持中性。身份撤销、关闭原因和保存结果均写文字，不暗示真实任务状态 |
| dialog（小窗口） | surface底、边界、最多约dialog-width，窄窗口内留边；标题、目标/原因、影响、按钮按阅读顺序排列。操作前确认有确认/取消；身份变化提醒按其分支显示按钮，不叠加窗口 |

组件行为对应EXPERIENCE.md的同名共用组件表，业务动作复用这些组件组合。小弹窗参考：[结束与降级两种窗口](mockups/dialog-states.html)、[PNG](mockups/dialog-states.png)。这两种状态不代表完成整套页面或原型测试。

## Do's and Don'ts（使用约束）

| 应采用 | 应避免 |
| --- | --- |
| 完整功能名、当前对象、主要动作清楚对应 | 把入口藏成难识别的图标或仅靠悬停出现 |
| 按角色显示功能，文字说明资格与角色变化 | 用管理权限保留来绕过资格规则，或将降级写成被撤销成员资格 |
| 统一深蓝与蓝紫规则，按表面层次和文字组织内容 | 每页换一套配色、重装饰或为视觉效果删已批准功能 |
| 计划、清单状态、实际使用分别表达 | 监控仪表、空闲保证、预约按钮或未经批准的任务控制 |
| 明确标记静态示意的虚构数据和用途 | 把图片认可、渲染检查写成实际试用或效果证明 |
