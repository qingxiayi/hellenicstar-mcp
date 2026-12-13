# MCP tools

本命盘与天象盘用 `applying_dynamic` 判断入出相，保留 `applying` 供旧客户端使用。古典评分可用 `planets` 过滤行星详情。

## 计算与传参

- 本命盘相位方向使用 `aspects[].applying_dynamic`。同地前瞻 86.4 秒，容许度减小为入相，增大为出相，变化不足时返回 `null`。四轴和福点、精神点也随时间移动。`settings.aspect_direction_field` 指向这一字段。旧 `applying` 供历史客户端兼容。
- `calculation_envelope.versions.calculation_core` 标明计算包版本。发布前在项目根目录运行 `python core_release.py --installed`，核对安装内容与发行包是否相同。
- 全部工具统一采用平均交点，返回的 `calculation_envelope.lunar_node_policy` 为 `mean`。本命相位和日返的旧字段 `true_*_lunar_node` 保留兼容。相位扫描请用 `north_node` 和 `south_node`，明确请求真交点会返回输入错误。
- 行运精确明细、生涯计数和木土过宫均保留逆行中间命中。过宫的 `duration_days` 计算到下一次过宫。土木周期的 `basis=birth_within_10_degrees` 是出生容许度起点，`exact_crossing` 才表示实际过点。
- 次限数据和图必须指定 `age` 或 `as_of` 其中一项。黄道释放第四级可直接使用第三级的 `start` 和 `sign_key` 或中文 `sign`。
- 组合盘宫头无效时保留比较盘与可计算的相位，`composite_house_status` 说明原因，组合落宫和宫头为空，组合图不可用。
- 普通时刻省略 `fold` 或传 0。夏令时重复时刻请先确认是哪一次。出生时刻缺少文件星历时会报错。

## 土木周期和逐次过轴

- 查看长期周期或全景图，用 `calculate_saturn_jupiter_cycles` 或 `render_saturn_jupiter_cycles`。同一轮经过同一轴点以首次顺行为主日期。出生时已在轴点 10° 内时，出生起点可能占用该轮节点，不能当成精确过轴。上一节点和下一节点按真实时间与 `as_of` 当日 UTC 正午比较。表格把未满一岁归在 0 岁，图按实际年龄定位。
- 查看每一次精确经过，用 `calculate_transits_to_natal`，指定 `target_scope="axes"`、`planet="jupiter"` 或 `"saturn"` 和起止日期，每次至多三年。`contact` 表示同组中的次数，`direction` 区分顺行和逆行。指定行运地点会改变当地显示时间，对齐日期时请用同一时区。重复经过不会重开周期。
- 查看两颗行运星彼此的全部精确相位，用 `scan_planetary_aspects`，指定 `jupiter`、`saturn` 和角度。此查询不使用本命轴点。

## 读数和边界

- `verify_natal_claims` 识别 `north_node`、`mean_north_node`、`mean_north_lunar_node`、平均北交点及对应的南交点名称。明确的真交点断言返回 `unverified`。核验兼容旧表的原始字段时，使用 `verify_calculation_claims` 按字段路径核对。
- `calculate_progressed_lunation` 以 `as_of` 的 UTC 正午为准，接受出生后 0–120 岁。通常返回 100 年时间线，需要时延长至 120 岁。超过上限的下一阶段留空。
- `calculate_solar_arc` 的 `settings.reference_date` 为参考日期。`wheel_date` 在指定年龄或采用年龄上限、下限时，按该年龄与出生时间换算。
- `calculate_lifetime_transit_summary` 前十一章各七年，最后一章覆盖 77–84 岁。总次数见 `total_events`，分组次数见 `counts`，各章年数与次数见 `chapters`。旧 `totals_by_*` 字段保留类别定义。
- `calculate_sky_chart` 的盘面使用当地整分钟，运动状态使用原始时刻。以 `chart_moment` 和 `motion_moment` 为准。相位窗口中，实际越出容许度早于日夜切换时，取真实越界时刻。
- 组合盘精确对冲的点若有两个中点，列在 `composite_chart.midpoint_candidates`，不自动选其中一个。宫主链两轨完全相同时合并显示。

## 按任务选择 / Choose by task

先区分“现在天空是什么”“它与某个人的本命盘有什么关系”和“何时精确成相”：

| 任务 / Task | 数据 / Data | 图片 / Image |
| --- | --- | --- |
| 天空星体位置，不需要本命或当地宫位 / Sky positions only | `get_current_sky` | — |
| 指定时刻、地点的天象盘 / Sky chart with local houses | `calculate_sky_chart` | `render_sky_chart` |
| 一个时刻的行运对本命相位 / Transit-to-natal snapshot | `get_transit_snapshot` | `render_transit_biwheel` |
| 一段时间内精确行运日期 / Exact transit dates over a range | `calculate_transits_to_natal` | — |
| 多技法阶段背景、精确接触及持续区间 / Multi-technique timeline | `calculate_timeline_synthesis` | — |
| 次限月相周期 / Progressed lunation cycle | `calculate_progressed_lunation` | — |
| 法达与年小限 / Firdaria and annual profections | `calculate_time_lords` | — |
| 黄道释放 / Zodiacal releasing | `calculate_zodiacal_releasing` | — |
| 琼斯分布格局 / Jones distribution | `calculate_classical_factors` includes Jones | `render_jones_pattern` |

行运时刻 `moment` 可以直接填当地日期和时间，例如 `2026-07-01T12:00`。天象盘与相位窗口按 `location_id` 解析。流年双盘、行运快照、精确行运和过宫按 `transit_location_id` 解析，省略时按出生地。按行运日期查历史时区和夏令时。日期范围的两端均包含当地当天。用 Z 或明确偏移指定的时刻保持不变。回拨重叠时工具返回两个候选。用户只需确认第一次或第二次，客户端用相应的 `candidates[].moment` 重试并保留出生参数。前拨跳过的时间需改选。按日期查询自动覆盖当天的所有实际时刻。没有地点的 `get_current_sky` 仍可用带偏移的时间或省略时刻取现在。

`as_of` 是 YYYY-MM-DD 参考日期，以上相关工具按 UTC 中午评估。出生年月日时分使用出生地民用时间，不能把行运时刻填进出生字段。天象盘的地点是观察地点，不要求是出生地。精确行运工具的四轴事件只支持合相，不能把空结果解释为没有其他四轴相位。

Render tools calculate and validate their own source; a preceding data call is unnecessary solely to draw the image. Choose data tools when structured fields are needed. Image display requires a client supporting MCP image content. For a broader task, start with `recommend_workflow` and follow `get_agent_protocol`.

本地本命重点接口新增 `planet_condition_assessments`（状态事实与三分3/2/1尊贵计分对照，非重要性排名）；见[计算口径](natal-condition-views.md)。线上工具与字段以实际返回和发布验收记录为准。

- `search_birthplace`
- `resolve_birth_coordinates`
- `calculate_natal_chart`
- `calculate_natal_structure_graph`
- `calculate_natal_salience`
- `render_natal_chart`
- `render_jones_pattern`
- `calculate_classical_factors`
- `calculate_lots`
- `calculate_zodiacal_releasing`
- `calculate_time_lords`
- `calculate_solar_arc`
- `calculate_transits_to_natal`
- `calculate_timeline_synthesis`
- `get_transit_snapshot`
- `calculate_saturn_jupiter_cycles`
- `calculate_house_ingresses`
- `calculate_progressed_lunation`
- `calculate_solar_return` 的 `solar_return.utc_precise` 保留起盘时刻的小数秒，复算宫头请用此值。原 `utc` 仍四舍五入到整秒。
- `render_solar_return_chart`
- `calculate_lunar_return` 的 `lunar_return.utc_precise` 保留起盘时刻的小数秒，复算宫头请用此值。原 `utc` 仍四舍五入到整秒。
- `render_lunar_return_chart`
- `calculate_secondary_progressions`
- `render_secondary_progressions_chart`
- `calculate_relationship_charts`
- `calculate_relationship_observation`
- `prepare_relationship_observation_note`
- `render_composite_chart`
- `calculate_davison_chart`
- `render_davison_chart`
- `calculate_relocation_chart`
- `render_relocation_chart`
- `get_current_sky`
- `calculate_house_rulers`
- `calculate_zodiacal_releasing_l4`
- `calculate_lifetime_transit_summary`
- `calculate_aspect_windows`
- `calculate_sky_chart`
- `render_sky_chart`
- `render_transit_biwheel`
- `render_solar_arc_biwheel`
- `render_saturn_jupiter_cycles`
- `verify_natal_claims`
- `verify_calculation_claims`
- `scan_planetary_aspects`
- `get_capabilities`
- `get_agent_protocol`
- `recommend_workflow`

## Natal priorities

`calculate_natal_salience` is separate from the graph tool. It defaults to an inclusive 6-degree `orb_view` for all ten planets and five major aspects; 8/10-degree views remain explicit alternatives. It accepts `scope`, `rulership`, `orb_view`, `tight_orb`, `axis_orb`, `include_mc_ruler`, `distribution_points`, `reception_policy`, and `dynamics_days` (1–90, default 30). It returns core structures, main external entries, classified candidates, complete profiles, semantic evidence links and availability. No configurable weights or global importance scores; explicitly labeled dignity-policy totals are returned separately in `planet_condition_assessments`. See [rules and examples](natal-salience.md).

Profiles also disclose day/night/participating triplicity roles without changing the engine's active-sect dignity policy. `resource_review` retains dispositor, mutual-reception, directed dignity, all five major-aspect and shared-configuration counterparts with their full condition/aspect context; these are associations for review, never remedy or efficacy verdicts.

`relationship_views` separates `dependency_review`, `direct_aspect_review`, and `context_review`, preserving `all_associations`, directed routes and both endpoint states. Request `include=["relationship_views"]` to receive this layer on its own; its state references resolve inside the layer. Dependency and direct-aspect lists may overlap and are not ranked. The selected `orb_view` governs direct contacts (default inclusive 6 degrees). See [fields and limitations](natal-relationship-views.md). Remote availability is verified against the actual response in the release record.

Additive `reading_plan`, `evidence_matrix` and `resource_checks` outputs provide a structure-first reading order, linked selection/context evidence, and candidate connections referenced to specific conditions or square/opposition pairs. Maximal configurations expand to contained motifs; no objects are deleted or scored. Candidate coverage can include all ten planets and is not a validated shortlist.

`priority_decisions` v4 indexes all terminal, dispositor, identity, axis, configuration, house and resource-connection roles without an importance tier. `resource_decisions` v3 separates established relationships, counterpart state and topic applicability. Missing classical dignity affects the state dimension only; retrograde, difficult-house links and unrelated hard aspects do not downgrade a relationship. The unreleased v1 tier and global resource-grade fields have been removed. See [the specification and migration](natal-salience.md).


`reception_facts` distinguishes directed dignity relations, sign geometry, and current degree-aspect membership. `resource_review` includes intrinsic conditions plus dispositor, dignity, conjunction, sextile/trine, square/opposition and shared-configuration routes, without efficacy judgments. The unreleased interpretation policy is withdrawn; no psychological hypotheses or action advice are returned.

`aspect_dynamics` reports instantaneous phase and bounded first exact hits, with individual/relative stations and sign changes. Missing ephemeris coverage remains explicit. Four reception policies expose satisfied, failed and unknown checks without deleting structural facts or implying efficacy.

## Parallel Jones perspective (v4)

`calculate_natal_salience` now returns `jones_view` and `view_comparison`. Request both with `include=["jones_view", "view_comparison"]`; add `schema_version` if needed in a selective response. These retain upstream shape roles, uncertainty and actual selected-orb contacts, alongside natal roles. They never promote natal focus, combine scores, or declare independent corroboration. The old `chart_pattern` natal selection family is removed; focal membership may change while complete profiles remain. Upstream core-opposition thresholds are disclosed separately from the default 6-degree contact view. See [contract and migration](natal-jones-parallel-view.md). See the release verification record for deployment status.

关系观察和人工记录参数见 [relationship-observation.md](relationship-observation.md)，时间层见 [relationship-observation-timing.md](relationship-observation-timing.md)。

## 综合时间线 / Multi-technique timeline

`calculate_timeline_synthesis` combines timing data over 1–3 birthplace calendar or rolling years. Version 3 expands slow-planet transits to ten natal planets, adds progressed Sun ingresses and lunation context, and returns continuous orb intervals in `aspect_windows`. Secondary planetary aspects and Moon ingresses already existed before this release. Read [field definitions and limits](timeline-synthesis.md) before interpreting exact events, clipped windows or unknown boundaries. Resonance groups remain a same-target timing rule, not inferred psychological themes.

Version 4 adds `natal_context`, `reading_windows`, `exact_contacts`, `concurrent_segments`, `window_overlaps`, `reading_layers` and `reading_counts`. Deployment status is recorded separately. Intersections and direct natal relationships explain grouping; axis-equivalent records are deduplicated only in the new reading views. Raw v3 fields remain unchanged.

Choose `target_year` for full calendar years or `start_date` (explicit YYYY-MM-DD) for rolling years, never both. `span_years` defaults to 1. The end anniversary is exclusive; Feb 29 clamps to Feb 28. Read `settings.query_range` before interpreting duration. Backgrounds, active periods and all reading views use those actual bounds.

## 宫位制

通用本命、宫主星、日返、月返、次限、戴维森与迁居工具及对应图片支持七种宫制。古典分析等方法保留明确限制，参见 [完整范围与计算口径](house-systems.md)。

## 精确行运重复接触

`calculate_transits_to_natal` 返回查询区间内每一次精确接触，包括中间逆行命中。
`settings.contact_policy` 为 `all_exact_contacts`；`contact` 保留接触序列中的真实序号及总次数。
小程序共享服务默认的首次/末次展示不因 MCP 的这一设置而改变。
