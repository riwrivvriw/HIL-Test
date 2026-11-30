import xml.etree.ElementTree as ET

def build_drawio():
    mxfile = ET.Element('mxfile', host='app.diagrams.net')
    diagram = ET.SubElement(mxfile, 'diagram', name='HIL-CI-CD-Pipeline-Architecture', id='hil_pipeline_arch_2026')
    model = ET.SubElement(diagram, 'mxGraphModel', 
                           dx='1422', dy='1022', grid='1', gridSize='10', 
                           guides='1', tooltips='1', connect='1', arrows='1', 
                           fold='1', page='1', pageScale='1', pageWidth='1650', pageHeight='1250', 
                           math='0', shadow='0')
    root = ET.SubElement(model, 'root')

    # Root layers
    ET.SubElement(root, 'mxCell', id='0')
    ET.SubElement(root, 'mxCell', id='1', parent='0')

    # Helper function to create vertex
    def add_vertex(cell_id, parent_id, value, style, x, y, w, h):
        c = ET.SubElement(root, 'mxCell', id=cell_id, parent=parent_id, value=value, style=style, vertex='1')
        ET.SubElement(c, 'mxGeometry', x=str(x), y=str(y), width=str(w), height=str(h), attrib={'as': 'geometry'})
        return c

    # Helper function to create edge
    def add_edge(edge_id, parent_id, source_id, target_id, style, value=''):
        c = ET.SubElement(root, 'mxCell', id=edge_id, parent=parent_id, source=source_id, target=target_id, value=value, style=style, edge='1')
        ET.SubElement(c, 'mxGeometry', relative='1', attrib={'as': 'geometry'})
        return c

    # -------------------------------------------------------------------------
    # Styles
    # -------------------------------------------------------------------------
    title_style = "text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;whiteSpace=wrap;rounded=0;fontFamily=Helvetica;fontStyle=1;"
    
    container_p1_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#F4FBF7;strokeColor=#107C41;strokeWidth=2.5;arcSize=3;align=left;verticalAlign=top;spacingLeft=18;spacingTop=12;fontFamily=Helvetica;fontStyle=1;fontSize=15;fontColor=#004D20;"
    container_p2_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFBF7;strokeColor=#D83B01;strokeWidth=2.5;arcSize=3;align=left;verticalAlign=top;spacingLeft=18;spacingTop=12;fontFamily=Helvetica;fontStyle=1;fontSize=15;fontColor=#8A2600;"
    container_p3_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#F7FAFE;strokeColor=#0078D4;strokeWidth=2.5;arcSize=3;align=left;verticalAlign=top;spacingLeft=18;spacingTop=12;fontFamily=Helvetica;fontStyle=1;fontSize=15;fontColor=#004578;"

    cloud_stage_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#E8F4FD;strokeColor=#0078D4;strokeWidth=1.5;arcSize=5;align=left;verticalAlign=top;spacingLeft=12;spacingTop=10;fontFamily=Helvetica;fontStyle=1;fontSize=12;fontColor=#004578;"
    agent_stage_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#EBF9F1;strokeColor=#107C41;strokeWidth=1.5;arcSize=5;align=left;verticalAlign=top;spacingLeft=12;spacingTop=10;fontFamily=Helvetica;fontStyle=1;fontSize=12;fontColor=#0E5B2F;"

    trigger_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#4A2574;strokeColor=#32145A;fontColor=#FFFFFF;fontFamily=Helvetica;fontStyle=1;fontSize=11;align=center;verticalAlign=middle;shadow=1;"
    trigger_chained_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#D83B01;strokeColor=#A80000;fontColor=#FFFFFF;fontFamily=Helvetica;fontStyle=1;fontSize=11;align=center;verticalAlign=middle;shadow=1;"
    
    step_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#605E5C;strokeWidth=1.2;fontFamily=Helvetica;fontSize=11;align=center;verticalAlign=middle;shadow=1;"
    step_agent_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#107C41;strokeWidth=1.2;fontFamily=Helvetica;fontSize=11;align=center;verticalAlign=middle;shadow=1;"
    step_cloud_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#0078D4;strokeWidth=1.2;fontFamily=Helvetica;fontSize=11;align=center;verticalAlign=middle;shadow=1;"
    
    artifact_style = "shape=note;whiteSpace=wrap;html=1;backgroundOutline=1;darkOpacity=0.05;fillColor=#FFF8E5;strokeColor=#B28A00;strokeWidth=1.2;fontFamily=Helvetica;fontSize=10;align=left;verticalAlign=top;spacingLeft=10;spacingTop=10;shadow=1;"
    hardware_style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#201F1E;strokeColor=#000000;fontColor=#FFFFFF;fontFamily=Helvetica;fontStyle=1;fontSize=11;align=center;verticalAlign=middle;shadow=1;"
    
    dash_edge_style = "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#605E5C;strokeWidth=1.5;dashed=1;endArrow=classic;endFill=1;fontSize=10;fontColor=#323130;"
    solid_edge_p1 = "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#107C41;strokeWidth=2;endArrow=classic;endFill=1;fontSize=10;fontColor=#0E5B2F;"
    solid_edge_p2 = "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#D83B01;strokeWidth=2;endArrow=classic;endFill=1;fontSize=10;fontColor=#8A2600;"
    solid_edge_p3 = "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#0078D4;strokeWidth=2;endArrow=classic;endFill=1;fontSize=10;fontColor=#004578;"
    chained_edge_style = "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#D83B01;strokeWidth=2.2;dashed=1;dashPattern=6 3;endArrow=block;endFill=1;fontSize=10;fontStyle=1;fontColor=#D83B01;labelBackgroundColor=#FFFFFF;"

    # -------------------------------------------------------------------------
    # 0. Header & Legend
    # -------------------------------------------------------------------------
    add_vertex('hdr_title', '1', 
               '&lt;b style=&quot;font-size: 20px; color: #1B1A19;&quot;&gt;Medical GI Endoscopy Insufflator &amp; Acoustic Leak Detection&lt;/b&gt;&lt;br&gt;&lt;span style=&quot;font-size: 13px; color: #605E5C;&quot;&gt;Azure DevOps Automated CI/CD Pipeline &amp; Closed-Loop Hardware-in-the-Loop (HIL) Test Station Architecture&lt;/span&gt;', 
               title_style, 50, 15, 1500, 48)

    add_vertex('leg_cloud', '1', '&#9729; Azure Cloud Runner&lt;br&gt;&lt;b&gt;ubuntu-latest&lt;/b&gt;', 
               'rounded=1;whiteSpace=wrap;html=1;fillColor=#E8F4FD;strokeColor=#0078D4;fontColor=#004578;fontSize=10;fontFamily=Helvetica;', 50, 68, 170, 32)
    add_vertex('leg_agent', '1', '&#128187; Self-Hosted Agent&lt;br&gt;&lt;b&gt;CTHTD198 (pool: hil)&lt;/b&gt;', 
               'rounded=1;whiteSpace=wrap;html=1;fillColor=#EBF9F1;strokeColor=#107C41;fontColor=#0E5B2F;fontSize=10;fontFamily=Helvetica;', 230, 68, 170, 32)
    add_vertex('leg_hw', '1', '&#129302; Physical Target DUT&lt;br&gt;&lt;b&gt;STM32 &amp; KR260 Hardware&lt;/b&gt;', 
               'rounded=1;whiteSpace=wrap;html=1;fillColor=#201F1E;strokeColor=#000000;fontColor=#FFFFFF;fontSize=10;fontFamily=Helvetica;', 410, 68, 170, 32)
    add_vertex('leg_art', '1', '&#128196; Published Artifact&lt;br&gt;&lt;b&gt;Binaries &amp; Test CSV Reports&lt;/b&gt;', 
               'rounded=1;whiteSpace=wrap;html=1;fillColor=#FFF8E5;strokeColor=#B28A00;fontColor=#323130;fontSize=10;fontFamily=Helvetica;', 590, 68, 170, 32)

    # -------------------------------------------------------------------------
    # PIPELINE 1: STM32-Build-Flash (Left Top)
    # -------------------------------------------------------------------------
    add_vertex('box_p1', '1', 'Pipeline 1: STM32-Build-Flash  (Mock Plant Simulator Firmware)', container_p1_style, 50, 110, 680, 480)
    
    # Trigger 1
    add_vertex('trig_p1', '1', '&lt;b&gt;Git Push Trigger&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px;&quot;&gt;paths: stm32_firmware/**&lt;/font&gt;', trigger_style, 80, 155, 190, 38)
    
    # Agent Box for P1
    add_vertex('stage_p1_agent', '1', 'Execution Environment: Self-Hosted Linux HIL PC  [CTHTD198 | pool: hil]', agent_stage_style, 80, 205, 620, 365)
    
    # Step 1.1: Checkout
    add_vertex('p1_s1', '1', '&lt;b&gt;checkout: self&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#605E5C;&quot;&gt;Pull embedded C sources to agent workspace&lt;/font&gt;', step_agent_style, 100, 245, 250, 40)
    
    # Step 1.2: West Build
    add_vertex('p1_s2', '1', '&lt;b&gt;1. Clean Build STM32 Firmware&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;west build -p always -b nucleo_h563zi .&lt;br&gt;&lt;b style=&quot;color:#107C41;&quot;&gt;Zephyr SDK 0.17.4 Toolchain&lt;/b&gt;&lt;/font&gt;', step_agent_style, 100, 310, 250, 50)
    
    # Step 1.3: Publish Artifact
    add_vertex('p1_art', '1', '&lt;b&gt;Publish Artifact:&lt;/b&gt;&lt;br&gt;&lt;b style=&quot;color:#004D20;&quot;&gt;stm32-firmware-hex&lt;/b&gt;&lt;br&gt;&bull; zephyr.hex (Intel HEX)&lt;br&gt;&bull; zephyr.bin (Raw Binary)&lt;br&gt;&bull; zephyr.elf (Symbols)&lt;br&gt;&lt;i style=&quot;font-size:9px; color:#605E5C;&quot;&gt;Published to Azure Pipeline&lt;/i&gt;', artifact_style, 380, 310, 290, 90)
    
    # Step 1.4: Flash STM32
    add_vertex('p1_s3', '1', '&lt;b&gt;2. Flash STM32 (Self-Healing)&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;Unlock /dev/ttyACM* &amp; west flash&lt;br&gt;&lt;b style=&quot;color:#107C41;&quot;&gt;Self-Healing Fallback:&lt;/b&gt; Nucleo Mass Storage copy&lt;/font&gt;', step_agent_style, 100, 395, 250, 52)
    
    # Hardware target: STM32
    add_vertex('hw_stm32', '1', '&#9889; &lt;b&gt;STM32H563ZI Nucleo Board (Plant Simulator)&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px;&quot;&gt;Connected via ST-Link USB V3 &amp; Virtual COM Port (/dev/ttyACM0)&lt;br&gt;Simulates GI Endoscopy cavity pressure, valves &amp; acoustic leak signals&lt;/font&gt;', hardware_style, 100, 480, 420, 52)

    # Connections in P1
    add_edge('e_p1_t1', '1', 'trig_p1', 'p1_s1', solid_edge_p1)
    add_edge('e_p1_1_2', '1', 'p1_s1', 'p1_s2', solid_edge_p1)
    add_edge('e_p1_2_art', '1', 'p1_s2', 'p1_art', dash_edge_style, 'Publish')
    add_edge('e_p1_2_3', '1', 'p1_s2', 'p1_s3', solid_edge_p1)
    add_edge('e_p1_3_hw', '1', 'p1_s3', 'hw_stm32', solid_edge_p1, 'ST-Link / Mass Storage')

    # -------------------------------------------------------------------------
    # PIPELINE 2: KR260-Deploy (Right Top)
    # -------------------------------------------------------------------------
    add_vertex('box_p2', '1', 'Pipeline 2: KR260-Deploy  (Acoustic Leak Detection DUT Application &amp; Bitstream)', container_p2_style, 760, 110, 770, 480)
    
    # Trigger 2
    add_vertex('trig_p2', '1', '&lt;b&gt;Git Push Trigger&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px;&quot;&gt;paths: bit/**, python_app/**&lt;/font&gt;', trigger_style, 790, 155, 210, 38)
    
    # Stage 1: Cloud
    add_vertex('stage_p2_cloud', '1', 'Stage 1: Lint &amp; Pack  [ubuntu-latest]', cloud_stage_style, 790, 205, 330, 365)
    
    add_vertex('p2_c1', '1', '&lt;b&gt;Verify Python App Syntax&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#605E5C;&quot;&gt;find python_app -name &quot;*.py&quot; -exec py_compile&lt;/font&gt;', step_cloud_style, 810, 245, 290, 40)
    add_vertex('p2_c2', '1', '&lt;b&gt;Inspect FPGA Assets (/bit)&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#605E5C;&quot;&gt;Validate .bit.bin, .dtbo, shell.json for xmutil&lt;/font&gt;', step_cloud_style, 810, 305, 290, 40)
    
    # Artifacts P2
    add_vertex('p2_art', '1', '&lt;b&gt;Publish Artifacts:&lt;/b&gt;&lt;br&gt;&bull; &lt;b&gt;kr260-python-app&lt;/b&gt; (controller source)&lt;br&gt;&bull; &lt;b&gt;kr260-bitstream&lt;/b&gt; (FPGA overlay + DTBO)&lt;br&gt;&lt;i style=&quot;font-size:9px; color:#605E5C;&quot;&gt;Stored in Azure Pipeline Storage&lt;/i&gt;', artifact_style, 810, 365, 290, 80)

    # Stage 2: Agent Deploy
    add_vertex('stage_p2_agent', '1', 'Stage 2: Target Deploy  [CTHTD198 | pool: hil]', agent_stage_style, 1150, 205, 360, 365)
    
    add_vertex('p2_a1', '1', '&lt;b&gt;Download Artifacts &amp; Ping DUT&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#605E5C;&quot;&gt;Check KR260 Online (192.168.1.100:22)&lt;br&gt;&lt;i&gt;Standalone mode fallback if offline&lt;/i&gt;&lt;/font&gt;', step_agent_style, 1170, 245, 320, 45)
    add_vertex('p2_a2', '1', '&lt;b&gt;SSH Sync Bitstream &amp; Hot-Reload&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;scp -r /bit -&gt; /lib/firmware/xilinx/kr260_app&lt;br&gt;&lt;b style=&quot;color:#D83B01;&quot;&gt;sudo xmutil loadapp kr260_app&lt;/b&gt;&lt;/font&gt;', step_agent_style, 1170, 310, 320, 48)
    add_vertex('p2_a3', '1', '&lt;b&gt;SSH Sync App &amp; Service Restart&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;scp -r /python_app -&gt; /home/petalinux/app&lt;br&gt;&lt;b style=&quot;color:#D83B01;&quot;&gt;sudo systemctl restart kr260-controller&lt;/b&gt;&lt;/font&gt;', step_agent_style, 1170, 375, 320, 48)
    
    # Hardware target: KR260
    add_vertex('hw_kr260', '1', '&#9881; &lt;b&gt;AMD Kria KR260 Robotics Starter Kit (DUT)&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px;&quot;&gt;PetaLinux OS (192.168.1.100) | FPGA Real-time Acoustic Leak DSP&lt;/font&gt;', hardware_style, 1170, 480, 320, 52)

    # Connections in P2
    add_edge('e_p2_t1', '1', 'trig_p2', 'p2_c1', solid_edge_p2)
    add_edge('e_p2_c1_c2', '1', 'p2_c1', 'p2_c2', solid_edge_p2)
    add_edge('e_p2_c2_art', '1', 'p2_c2', 'p2_art', solid_edge_p2)
    add_edge('e_p2_art_a1', '1', 'p2_art', 'p2_a1', dash_edge_style, 'Download')
    add_edge('e_p2_a1_a2', '1', 'p2_a1', 'p2_a2', solid_edge_p2)
    add_edge('e_p2_a2_a3', '1', 'p2_a2', 'p2_a3', solid_edge_p2)
    add_edge('e_p2_a3_hw', '1', 'p2_a3', 'hw_kr260', solid_edge_p2, 'SSH/SCP Sync')

    # -------------------------------------------------------------------------
    # PIPELINE 3: KR260-HIL-Test (Bottom Container)
    # -------------------------------------------------------------------------
    add_vertex('box_p3', '1', 'Pipeline 3: KR260-HIL-Test  (Automated Hardware-in-the-Loop Test Station Orchestrator)', container_p3_style, 50, 620, 1480, 580)

    # Triggers for P3
    add_vertex('trig_p3_p1', '1', '&#128279; &lt;b&gt;Chained Trigger 1&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px;&quot;&gt;resources.pipelines: STM32-Build-Flash&lt;br&gt;(Fires when STM32 flash completes)&lt;/font&gt;', trigger_chained_style, 80, 665, 270, 42)
    add_vertex('trig_p3_direct', '1', '&lt;b&gt;Direct Git Push Trigger&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px;&quot;&gt;paths: test_script/**, pipelines/kr260-hil-test.yml&lt;br&gt;(Fires on test script modification)&lt;/font&gt;', trigger_style, 380, 665, 280, 42)
    add_vertex('trig_p3_p2', '1', '&#128279; &lt;b&gt;Chained Trigger 2&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px;&quot;&gt;resources.pipelines: kr260_deploy&lt;br&gt;(Fires when KR260 deploy completes)&lt;/font&gt;', trigger_chained_style, 690, 665, 270, 42)

    # Chained Pipeline Resource Connectors!
    add_edge('e_chain_p1', '1', 'p1_s3', 'trig_p3_p1', chained_edge_style, 'Auto-trigger on Flash Success')
    add_edge('e_chain_p2', '1', 'p2_a3', 'trig_p3_p2', chained_edge_style, 'Auto-trigger on Deploy Success')

    # Stage 1 Cloud in P3
    add_vertex('stage_p3_cloud', '1', 'Stage 1: Verify &amp; Pack Test Suite  [ubuntu-latest]', cloud_stage_style, 80, 730, 320, 445)
    
    add_vertex('p3_c1', '1', '&lt;b&gt;Pure Python Syntax Gatekeeper&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#605E5C;&quot;&gt;find test_script -name &quot;*.py&quot; -exec py_compile&lt;br&gt;&lt;b style=&quot;color:#0078D4;&quot;&gt;Zero Network Dependency (Fast: 2s)&lt;/b&gt;&lt;/font&gt;', step_cloud_style, 100, 770, 280, 48)
    
    # Artifact: test_script (EXACTLY matching user screenshot!)
    add_vertex('p3_art_testscript', '1', '&lt;b&gt;Publish Artifact: test_script&lt;/b&gt; (74 KB)&lt;br&gt;&bull; &lt;b&gt;pytest.ini&lt;/b&gt; (280 B)&lt;br&gt;&bull; &lt;b&gt;requirements.txt&lt;/b&gt; (27 B)&lt;br&gt;&bull; &lt;b&gt;tests/&lt;/b&gt; (73 KB)&lt;br&gt;&nbsp;&nbsp;&nbsp;&bull; __pycache__/ (38 KB)&lt;br&gt;&nbsp;&nbsp;&nbsp;&bull; &lt;b&gt;clinical_scenarios.json&lt;/b&gt; (5 KB)&lt;br&gt;&nbsp;&nbsp;&nbsp;&bull; &lt;b&gt;conftest.py&lt;/b&gt; (7 KB)&lt;br&gt;&nbsp;&nbsp;&nbsp;&bull; &lt;b&gt;test_hil_stm32.py&lt;/b&gt; (25 KB)&lt;br&gt;&lt;i style=&quot;font-size:9px; color:#605E5C;&quot;&gt;Published from Cloud Gatekeeper Stage&lt;/i&gt;', artifact_style, 100, 835, 280, 160)

    # Connections from triggers to cloud stage
    add_edge('e_p3_t1_c', '1', 'trig_p3_p1', 'p3_c1', solid_edge_p3)
    add_edge('e_p3_td_c', '1', 'trig_p3_direct', 'p3_c1', solid_edge_p3)
    add_edge('e_p3_t2_c', '1', 'trig_p3_p2', 'p3_c1', solid_edge_p3)
    add_edge('e_p3_c1_art', '1', 'p3_c1', 'p3_art_testscript', solid_edge_p3)

    # Stage 2 Agent in P3
    add_vertex('stage_p3_agent', '1', 'Stage 2: Execute Hardware-in-the-Loop Suite  [CTHTD198 | pool: hil]', agent_stage_style, 430, 730, 620, 445)

    add_vertex('p3_a1', '1', '&lt;b&gt;1. Download Artifact &amp; Pre-Test Purge&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;download: test_script&lt;br&gt;&lt;b style=&quot;color:#A80000;&quot;&gt;rm -rf reports &amp;&amp; mkdir -p reports&lt;/b&gt; (Purge stale reports)&lt;br&gt;Unlock Serial: lsof -t /dev/ttyACM* | kill -9&lt;/font&gt;', step_agent_style, 450, 770, 310, 55)
    
    add_vertex('p3_a2', '1', '&lt;b&gt;2. VirtualEnv Setup &amp; Pytest Execution&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;source .venv/bin/activate &amp;&amp; pip install -r requirements.txt&lt;br&gt;&lt;b style=&quot;color:#107C41;&quot;&gt;pytest tests/ -v -s --csv=reports/test_results.csv --junitxml=reports/junit.xml&lt;/b&gt;&lt;/font&gt;', step_agent_style, 450, 845, 310, 58)

    # Closed-Loop Hardware Bench Diagram inside P3
    add_vertex('p3_hw_bench', '1', '&#129302; &lt;b&gt;Physical Closed-Loop Testbed Hardware Linkage&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#FFFFFF;&quot;&gt;&bull; PC &lt;-- USB ST-Link VCP (/dev/ttyACM0) --&gt; STM32 Nucleo (Insufflator Sensor Plant Sim)&lt;br&gt;&bull; PC &lt;-- Ethernet LAN (192.168.1.100) --&gt; KR260 DUT (FPGA Acoustic Leak Detector)&lt;br&gt;&bull; STM32 &lt;== Real-time GPIO Trigger &amp; Analog/Acoustic Injection ==&gt; KR260 DUT&lt;/font&gt;', hardware_style, 450, 930, 580, 80)

    # Connections within Stage 2
    add_edge('e_p3_art_a1', '1', 'p3_art_testscript', 'p3_a1', dash_edge_style, 'Download')
    add_edge('e_p3_a1_a2', '1', 'p3_a1', 'p3_a2', solid_edge_p3)
    add_edge('e_p3_a2_bench', '1', 'p3_a2', 'p3_hw_bench', solid_edge_p3, 'Exercise Closed-Loop HW')

    # Output Artifacts & Compliance Stage
    add_vertex('stage_p3_out', '1', 'Verification Outputs &amp; Compliance Evidence', cloud_stage_style, 1080, 730, 420, 445)

    # Artifact: HIL_Test_Results_CSV (EXACTLY matching user screenshot!)
    add_vertex('p3_art_results', '1', '&lt;b&gt;Publish Artifact: HIL_Test_Results_CSV&lt;/b&gt; (16 KB)&lt;br&gt;&bull; &lt;b&gt;junit.xml&lt;/b&gt; (2 KB - Machine-readable test summary)&lt;br&gt;&bull; &lt;b&gt;test_results_YYYY-MM-DD_HH-MM.csv&lt;/b&gt; (5 KB)&lt;br&gt;&nbsp;&nbsp;&nbsp;&bull; Clinical Scenario IDs (CRS, MB, SB, Cough, Spike)&lt;br&gt;&nbsp;&nbsp;&nbsp;&bull; Pressure Readings &amp; Leak Thresholds (sccm)&lt;br&gt;&nbsp;&nbsp;&nbsp;&bull; Microsecond Detection Latency &amp; Status (PASS/FAIL)&lt;br&gt;&lt;i style=&quot;font-size:9px; color:#A80000;&quot;&gt;&bull; Purged stale runs: Cleaned single evidence per run&lt;/i&gt;', artifact_style, 1100, 770, 380, 130)

    # Azure Test Dashboard
    add_vertex('p3_dash', '1', '&#128202; &lt;b&gt;PublishTestResults@2 (Azure Test Dashboard)&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;Uploads junit.xml into Azure DevOps &quot;Tests&quot; tab&lt;br&gt;Provides pass rate charts, run duration &amp; error stack traces&lt;/font&gt;', step_style, 1100, 920, 380, 52)

    # Jama Connect Compliance Evidence
    add_vertex('p3_jama', '1', '&#127973; &lt;b&gt;Jama Connect &amp; Audit Traceability (V&amp;V)&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:9px; color:#232733;&quot;&gt;Single timestamped CSV attached as formal V&amp;V test evidence&lt;br&gt;FDA / ISO 13485 Medical GI Insufflator verification ready&lt;/font&gt;', step_style, 1100, 990, 380, 55)

    # Connectors to outputs
    add_edge('e_p3_a2_art', '1', 'p3_a2', 'p3_art_results', solid_edge_p3, 'Publish')
    add_edge('e_p3_a2_dash', '1', 'p3_a2', 'p3_dash', solid_edge_p3, 'Publish JUnit')
    add_edge('e_p3_art_jama', '1', 'p3_art_results', 'p3_jama', dash_edge_style, 'Evidence Link')

    return ET.tostring(mxfile, encoding='utf-8').decode('utf-8')

xml_str = build_drawio()
with open("c:/Users/th62034660/Desktop/test/Firmware Test Station/pipeline_flow.drawio", "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str)

# Also update the user's uploaded drawio in brain
with open("C:/Users/th62034660/.gemini/antigravity/brain/97261178-235e-48c9-9cdd-a926db449a63/.user_uploaded/media_1795742221753_08dc7128.drawio", "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str)

print("Regenerated pipeline_flow.drawio successfully!")
