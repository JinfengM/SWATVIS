# SWATVIS 1.2.2 for Windows

[Download SWATVIS1.2.2-setup.exe](https://media.githubusercontent.com/media/JinfengM/SWATVIS/Windows-1.2.2/setup/SWATVIS1.2.2-setup.exe) · Windows x64 · 668 MB

The offline installer includes PostgreSQL 16.10, PostGIS 3.7.0, and the GeoServer and Python runtimes. The setup wizard is in English. The application supports English and Chinese.

Close earlier SWATVIS
windows and start **SWATVIS 1.2.2** after installation. Older shortcuts can
still launch older versions. Use **Import and publish** to replace previously
imported results and styles. Republishing from an old database cannot restore
digits lost on import. Local publication and the plain map background work
offline. External basemaps require a network connection.

## Install and run

1. Download `SWATVIS1.2.2-setup.exe`, run it, and approve Windows administrator elevation.
2. If Setup finds an existing PostgreSQL installation, choose whether to use it or install the independent bundled instance. To use the bundled database, choose **No** when asked whether to use the existing installation.
3. Open SWATVIS. For a new user profile, the bundled connection is filled automatically. If you chose your own PostgreSQL instance, enter its port, database, username, and password in **Database settings** and select **Test and save**.
4. Select a model directory containing `output.hru` and `file.cio` from the same simulation. If SWATVIS cannot automatically find matching HRU geometry, select the HRU boundary Shapefile. Select your variables and temporal scale, then click **Import and publish**.

## Try the example dataset

1. Open **SWATVIS 1.2.2 example** from the Start menu to locate the bundled data (normally `C:\Program Files\SWATVIS 1.2.2\example`). The repository copy is [setup/example](example).
2. Under **Model inputs**, click **Select directory** and choose this example folder. Check that SWATVIS selects `geometry/fullhru.shp` and the `HRUGIS` field. For your own simulation keep `file.cio` beside `output.hru` and place the matching Shapefile, .shx, .dbf and .prj in the geometry subfolder.
3. Set **Variable** to **Surface runoff generation (SURQ_GEN)** and **Temporal scale** to **Monthly**. Under **Publish additional variables**, also select **Sediment yield (SYLD)**. Set **Run mode** to **Import and publish**, then click **Import and publish**. If the database connection fails on port `5432`, follow the instructions in the next section.
4. When **Publication complete** appears, use the map's time slider or **Play time series** to explore the results, or select **Compare two dates** to view two dates side by side. This example includes 364 HRUs and covers 2009–2018, with 120 monthly and 10 annual time steps.

## Reproduce Table 1

Select the following variable and period. In the desktop application the
yearly selector is labelled **Annual**. Each listed polygon is in the highest
class. To verify the numbers, use the source lines below, including the nine
header lines. The map legend displays intervals, not individual HRU values.

| Line in output.hru | GIS | Variable | Period | Value | Interval |
|---|---|---|---|---:|---|
| 11664 | 000010007 | SURQ_GEN | July 2011 | 106.227 mm | (19.356, 106.814] |
| 12016 | 000260016 | SYLD | July 2011 | 207.012 t/ha | (2.812, 210.315] |
| 14052 | 000170011 | SYLD | Annual 2011 | 205.246 t/ha | (9.168, 305.598] |

To check all three queries and colours automatically, keep SWATVIS open after
publishing both variables. Select **Export map configuration** and save
`geoserver_config.js`. From the root of the [SWATVIS 1.2.2 for Windows checkout](https://github.com/JinfengM/SWATVIS/tree/Windows-1.2.2)
run these optional commands in a Python environment:

```powershell
python -m pip install requests pillow shapely
python setup/check_maps.py "C:\path\to\geoserver_config.js"
```

Replace the quoted path with the exported file. This read-only check uses the
current local service URL. Export again after restarting the application.
It compares the source and WFS values, then samples the WMS image inside each
polygon. Each result should report `WFS matches, WMS class 10`. Direct database
access is unnecessary. The separate source workflow also queries PostGIS.

For Figure 5 compare September 2012 and September 2015 using monthly runoff.
For Figure 6 compare annual sediment yield in 2012 and 2015. The comparison
shows the endpoints. Use [the four-year check](../README.md#reproducing-the-worked-examples)
to identify the 23 HRUs above 9.168 t/ha throughout 2012–2015.

## What was checked

The desktop worker includes the [V1.1.1 Python module](../src/swat_vector_time_pipeline.py)
as swat_public, with the [desktop adapter](desktop_adapter.py) for local services,
available frames and configuration transfer. The [desktop viewer](desktop_viewer.js)
retains bilingual controls. The source and desktop interfaces differ. Both use
the full fixed-width fields, summary validation, shared scale limits and
(lower, upper] labels with a separate zero class for the example.

We extracted the packaged files and ran the worker with an isolated instance of
the bundled PostgreSQL/PostGIS and GeoServer. The three source values agreed
with PostGIS and the WFS query. The WMS colour sampled inside each polygon
matched class 10. In a separate offline Chrome check, both panes produced all
120 monthly and ten annual keys in America/Chicago and Asia/Shanghai for both
variables. These checks did not exercise administrator elevation or service
registration. We recorded the earlier 90 s and 40 s intervals using
SWATVIS 1.2.1 for Windows. We did not repeat those timings for this package.

Optional check with Python 3.10 or later from this repository root on Windows:
`python setup/check_installation.py`. It compares key installed files with
[the manifest](checksums.json), then calls the installed worker in inspection
mode. No service is required. Expected output includes 364 HRUs, 47,320 retained
records, 120 months and ten years. For automated live map checks with the
command-line publisher use the [source workflow](../README.md#reproducing-the-published-example)
with the example task and workspace. The desktop generates its own names.

## If the connection on port 5432 fails

The bundled instance uses an available local port. Setup can choose another port, such as `5433`, if `5432` is occupied or reserved by another installation. A previously saved connection may still point to `5432`.

1. Open **Database settings** in SWATVIS.
2. Click **Use the bundled database**. SWATVIS loads the bundled port and credentials, tests the connection, and saves it on success.
3. Close the dialog after the PostGIS connection test succeeds, then run **Import and publish**.

The button is available when the bundled instance was configured for your Windows account. If you chose to reuse an existing instance, use its connection details or rerun Setup and choose the bundled instance.

## 中文安装说明

1. 下载并运行 `SWATVIS1.2.2-setup.exe`，确认 Windows 管理员授权。
2. 如果安装器询问是否使用现有 PostgreSQL，选择 **Yes** 可继续使用现有数据库，选择 **No** 可安装独立的随附数据库。
3. 打开 SWATVIS，选择同时包含 `output.hru` 和 `file.cio` 的模型目录。按需指定 HRU 边界 Shapefile，然后选择指标和时间尺度，点击「导入并发布」。

### 使用示例数据

1. 安装后从开始菜单打开「SWATVIS 1.2.2 example」，找到程序自带的 example 文件夹。仓库中的 setup/example 提供相同样例。
2. 打开 SWATVIS，在「模型输入」中点击「选择目录」，选择上述 example 文件夹。软件会自动查找 `geometry/fullhru.shp` 并匹配 `HRUGIS` 字段。如果未自动识别，在「HRU 边界」旁点击「选择文件」，选择 `geometry/fullhru.shp`，并将「HRU 编号字段」设为 `HRUGIS`。
3. 将「指标」设为「地表径流产生量（SURQ_GEN）」，将「时间尺度」设为「月尺度」。展开「同时发布其他指标」并勾选产沙量（SYLD）。将「运行方式」设为「导入并发布」，然后点击「导入并发布」。如果 `5432` 端口连接失败，按下一节处理。
4. 看到「发布完成」后，可用地图时间滑块或「播放时间序列」查看结果，也可用「双图时点对比」并排查看两个时点。示例包含 364 个 HRU，覆盖 2009–2018 年，提供 120 个逐月时点和 10 个逐年时点。

旧版用户请关闭旧程序并从新版快捷方式启动。请使用「导入并发布」重新读取原始文件，仅从旧数据库重新发布无法恢复曾被截掉的数字。上方表格给出了论文表 1 的逐条验证位置。

### 默认 5432 端口连接失败

随附数据库可能使用其他端口，例如 `5433`。如果软件仍在尝试旧连接，请打开「数据库设置」，点击 **Use the bundled database（使用随附数据库）**。客户端会自动读取正确的端口和账号密码，在测试成功后保存。首次安装时若选择了复用现有数据库，可填写该数据库的实际连接参数，或重新运行安装包选择独立的随附数据库。

## Installer checksum

SHA-256 `6ef958aada74dca667f023e768f60814bbfbb28372b12ca4b3ad8d86f4b34c87`
