import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import json
import os
from datetime import datetime

class ModuleDiagramGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title("Module Diagram Generator - 增强版（分组管理）")
        self.root.geometry("1200x750")
        
        # 存储端口数据
        self.ports_data = []
        self.groups = {}  # 存储分组信息：{group_name: [port_index1, port_index2, ...]}
        
        # 固定宽度设置
        self.FIXED_MODULE_WIDTH = 200
        self.TITLE_HEIGHT = 40
        self.MIN_MODULE_HEIGHT = 200
        self.PORT_SPACING = 35
        self.VERTICAL_MARGIN = 20
        
        # 连接线设置
        self.connection_line_length = 50
        self.line_width = 2
        self.arrow_size = (8, 10, 5)
        self.text_offset_from_line = 5
        self.text_y_offset = 6
        
        # 创建主框架
        self.create_widgets()
        self.load_default_data()
        
        # 绑定窗口大小变化事件
        self.diagram_canvas.bind('<Configure>', self.on_canvas_configure)
    
    def on_canvas_configure(self, event):
        """画布大小变化时重绘框图"""
        self.generate_diagram()
    
    def create_widgets(self):
        # 主容器
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # 左侧编辑区域
        left_frame = ttk.LabelFrame(main_frame, text="接口定义表格", width=550)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # 模块名称和参数输入
        control_frame = ttk.Frame(left_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 模块名称
        module_frame = ttk.Frame(control_frame)
        module_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(module_frame, text="模块名称:").pack(side=tk.LEFT)
        self.module_name_var = tk.StringVar(value="uart_controller")
        ttk.Entry(module_frame, textvariable=self.module_name_var, width=20).pack(side=tk.LEFT, padx=5)
        
        # 分组管理按钮
        group_frame = ttk.Frame(control_frame)
        group_frame.pack(side=tk.LEFT, fill=tk.X, padx=20)
        ttk.Button(group_frame, text="📁 管理分组", command=self.manage_groups).pack(side=tk.LEFT, padx=2)
        
        # 主题选择
        theme_frame = ttk.Frame(control_frame)
        theme_frame.pack(side=tk.RIGHT, fill=tk.X)
        ttk.Label(theme_frame, text="主题:").pack(side=tk.LEFT)
        self.theme_var = tk.StringVar(value="modern")
        theme_combo = ttk.Combobox(theme_frame, textvariable=self.theme_var, 
                                  values=["modern", "classic", "minimal", "dark"], 
                                  state="readonly", width=10)
        theme_combo.pack(side=tk.LEFT, padx=5)
        theme_combo.bind('<<ComboboxSelected>>', lambda e: self.generate_diagram())
        
        # 显示当前尺寸信息
        size_frame = ttk.Frame(control_frame)
        size_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=20)
        self.size_label = ttk.Label(size_frame, text="模块尺寸: 200×计算中...")
        self.size_label.pack(side=tk.LEFT)
        
        # 创建表格框架
        table_frame = ttk.Frame(left_frame)
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建表格（增加分组列）
        self.create_table(table_frame)
        
        # 按钮区域
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        # 按钮行
        btn_row1 = ttk.Frame(button_frame)
        btn_row1.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(btn_row1, text="➕ 添加接口", command=self.add_port).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_row1, text="✏️ 编辑选中", command=self.edit_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_row1, text="🗑️ 删除选中", command=self.delete_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_row1, text="🌀 清空所有", command=self.clear_all).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_row1, text="🔄 生成框图", command=self.draw_diagram).pack(side=tk.LEFT, padx=2)
        
        btn_row2 = ttk.Frame(button_frame)
        btn_row2.pack(fill=tk.X)
        
        ttk.Button(btn_row2, text="📋 输出信号列表", command=self.export_signal_list).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_row2, text="💾 保存框图图片", command=self.save_diagram_image).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_row2, text="📄 保存JSON文件", command=self.save_json_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_row2, text="📊 统计信息", command=self.show_statistics).pack(side=tk.LEFT, padx=2)
        
        # 右侧预览区域
        right_frame = ttk.LabelFrame(main_frame, text="模块框图预览", width=550)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 框图画布
        canvas_frame = ttk.Frame(right_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.diagram_canvas = tk.Canvas(
            canvas_frame,
            bg='#ffffff',
            bd=2,
            relief=tk.GROOVE,
            highlightthickness=0
        )
        self.diagram_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 创建选项卡
        notebook = ttk.Notebook(right_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        
        # JSON预览标签页
        json_frame = ttk.Frame(notebook)
        notebook.add(json_frame, text="JSON定义")
        
        self.json_preview = scrolledtext.ScrolledText(
            json_frame,
            font=('Consolas', 9)
        )
        self.json_preview.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 信号列表预览标签页
        signal_frame = ttk.Frame(notebook)
        notebook.add(signal_frame, text="信号列表")
        
        self.signal_preview = scrolledtext.ScrolledText(
            signal_frame,
            font=('Consolas', 10)
        )
        self.signal_preview.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def create_table(self, parent):
        """创建表格（增加分组列）"""
        table_container = ttk.Frame(parent)
        table_container.pack(fill=tk.BOTH, expand=True)
        
        v_scrollbar = ttk.Scrollbar(table_container)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 增加分组列
        columns = ('序号', '接口名称', '方向', '位宽', '分组', '描述')
        self.table = ttk.Treeview(
            table_container,
            columns=columns,
            show='headings',
            yscrollcommand=v_scrollbar.set,
            height=15
        )
        
        # 配置列
        self.table.column('序号', width=50, anchor=tk.CENTER)
        self.table.column('接口名称', width=100, anchor=tk.W)
        self.table.column('方向', width=60, anchor=tk.CENTER)
        self.table.column('位宽', width=60, anchor=tk.CENTER)
        self.table.column('分组', width=80, anchor=tk.CENTER)
        self.table.column('描述', width=150, anchor=tk.W)
        
        # 设置列标题
        for col in columns:
            self.table.heading(col, text=col)
        
        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.config(command=self.table.yview)
        
        # 绑定事件
        self.table.bind('<Double-1>', self.on_double_click)
        self.create_context_menu()
    
    def create_context_menu(self):
        """创建右键菜单（增加分组操作）"""
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="编辑选中行", command=self.edit_selected)
        self.context_menu.add_command(label="删除选中行", command=self.delete_selected)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="设置分组", command=self.set_group_for_selected)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="在上方插入", command=lambda: self.insert_above())
        self.context_menu.add_command(label="在下方插入", command=lambda: self.insert_below())
        
        self.table.bind('<Button-3>', self.show_context_menu)
    
    def show_context_menu(self, event):
        item = self.table.identify_row(event.y)
        if item:
            self.table.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def manage_groups(self):
        """分组管理对话框"""
        GroupManagerDialog(self.root, self.groups, self.update_group_display)
    
    def set_group_for_selected(self):
        """为选中的信号设置分组"""
        selection = self.table.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要设置分组的行")
            return
        
        # 获取现有分组名称
        group_names = list(self.groups.keys())
        if not group_names:
            group_names = ["未分组"]
        
        dialog = GroupDialog(self.root, "设置分组", group_names)
        if dialog.result:
            group_name = dialog.result
            for item in selection:
                index = int(self.table.item(item, 'values')[0]) - 1
                if 0 <= index < len(self.ports_data):
                    # 更新端口数据
                    self.ports_data[index]['group'] = group_name
                    
                    # 更新表格显示
                    values = list(self.table.item(item, 'values'))
                    values[4] = group_name  # 分组列
                    self.table.item(item, values=values)
            
            # 更新分组索引
            self.update_group_index()
            self.update_json_preview()
            self.update_signal_list()
            self.generate_diagram()
    
    def update_group_index(self):
        """更新分组索引"""
        self.groups = {}
        for i, port in enumerate(self.ports_data):
            group_name = port.get('group', '未分组')
            if group_name not in self.groups:
                self.groups[group_name] = []
            self.groups[group_name].append(i)
    
    def update_group_display(self, new_groups):
        """更新分组显示"""
        self.groups = new_groups
        # 更新所有端口的分组信息
        for group_name, indices in self.groups.items():
            for index in indices:
                if 0 <= index < len(self.ports_data):
                    self.ports_data[index]['group'] = group_name
        
        # 更新表格显示
        for i, item in enumerate(self.table.get_children()):
            if i < len(self.ports_data):
                values = list(self.table.item(item, 'values'))
                values[4] = self.ports_data[i].get('group', '未分组')
                self.table.item(item, values=values)
        
        self.update_json_preview()
        self.update_signal_list()
        self.generate_diagram()
    
    def load_default_data(self):
        """加载默认数据（增加分组信息）"""
        default_ports = [
            ("1", "clk", "input", "1", "时钟", "系统时钟"),
            ("2", "rst_n", "input", "1", "复位", "异步复位(低有效)"),
            ("3", "tx_data", "input", "8", "发送", "发送数据"),
            ("4", "tx_enable", "input", "1", "发送", "发送使能"),
            ("5", "rx_data", "output", "8", "接收", "接收数据"),
            ("6", "rx_valid", "output", "1", "接收", "接收数据有效"),
            ("7", "tx_ready", "output", "1", "发送", "发送就绪"),
            ("8", "baud_rate", "input", "16", "配置", "波特率设置")
        ]
        
        for port in default_ports:
            self.table.insert('', tk.END, values=port)
            self.ports_data.append({
                'name': port[1],
                'direction': port[2],
                'width': int(port[3]) if port[3].isdigit() else port[3],
                'group': port[4],
                'description': port[5]
            })
        
        self.update_group_index()
        self.update_json_preview()
        self.update_signal_list()
    
    def add_port(self):
        dialog = PortDialog(self.root, "添加接口", groups=list(self.groups.keys()))
        if dialog.result:
            self.add_port_data(dialog.result)
    
    def add_port_data(self, port_data):
        index = str(len(self.ports_data) + 1)
        group_name = port_data.get('group', '未分组')
        self.table.insert('', tk.END, values=(
            index, port_data['name'], port_data['direction'], 
            str(port_data['width']), group_name, port_data.get('description', '')
        ))
        self.ports_data.append(port_data)
        self.update_group_index()
        self.update_json_preview()
        self.update_signal_list()
        self.generate_diagram()
    
    def edit_selected(self):
        selection = self.table.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要编辑的行")
            return
        
        item = selection[0]
        values = self.table.item(item, 'values')
        index = int(values[0]) - 1
        
        if 0 <= index < len(self.ports_data):
            dialog = PortDialog(self.root, "编辑接口", self.ports_data[index], list(self.groups.keys()))
            if dialog.result:
                group_name = dialog.result.get('group', '未分组')
                self.table.item(item, values=(
                    values[0], dialog.result['name'], dialog.result['direction'],
                    str(dialog.result['width']), group_name, dialog.result.get('description', '')
                ))
                self.ports_data[index] = dialog.result
                self.update_group_index()
                self.update_json_preview()
                self.update_signal_list()
                self.generate_diagram()
    
    def on_double_click(self, event):
        self.edit_selected()
    
    def insert_above(self):
        selection = self.table.selection()
        if selection:
            self.insert_port(selection[0], 'above')
    
    def insert_below(self):
        selection = self.table.selection()
        if selection:
            self.insert_port(selection[0], 'below')
    
    def insert_port(self, reference_item, position):
        dialog = PortDialog(self.root, "插入接口", groups=list(self.groups.keys()))
        if dialog.result:
            ref_index = self.table.index(reference_item)
            if position == 'below':
                ref_index += 1
            
            index = str(len(self.ports_data) + 1)
            group_name = dialog.result.get('group', '未分组')
            self.table.insert('', ref_index, values=(
                index, dialog.result['name'], dialog.result['direction'],
                str(dialog.result['width']), group_name, dialog.result.get('description', '')
            ))
            self.ports_data.insert(ref_index, dialog.result)
            self.renumber_ports()
            self.update_group_index()
            self.update_json_preview()
            self.update_signal_list()
            self.generate_diagram()
    
    def delete_selected(self):
        selection = self.table.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要删除的行")
            return
        
        if messagebox.askyesno("确认删除", "确定要删除选中的接口吗？"):
            for item in reversed(selection):
                index = int(self.table.item(item, 'values')[0]) - 1
                self.table.delete(item)
                if 0 <= index < len(self.ports_data):
                    del self.ports_data[index]
            
            self.renumber_ports()
            self.update_group_index()
            self.update_json_preview()
            self.update_signal_list()
            self.generate_diagram()
    
    def clear_all(self):
        if messagebox.askyesno("确认清空", "确定要清空所有接口吗？"):
            for item in self.table.get_children():
                self.table.delete(item)
            self.ports_data.clear()
            self.groups.clear()
            self.update_json_preview()
            self.update_signal_list()
            self.generate_diagram()
    
    def renumber_ports(self):
        for i, item in enumerate(self.table.get_children()):
            values = list(self.table.item(item, 'values'))
            values[0] = str(i + 1)
            self.table.item(item, values=values)
    
    def update_json_preview(self):
        spec = {
            "module_name": self.module_name_var.get(),
            "ports": self.ports_data,
            "groups": self.groups
        }
        self.json_preview.delete(1.0, tk.END)
        self.json_preview.insert(1.0, json.dumps(spec, indent=2, ensure_ascii=False))
    
    #def update_signal_list(self):
    #   """更新信号列表预览（按分组排序）"""
    #   if not self.ports_data:
    #       self.signal_preview.delete(1.0, tk.END)
    #       self.signal_preview.insert(1.0, "没有定义任何接口信号")
    #       return
    #   
    #   module_name = self.module_name_var.get()
    #   
    #   # 生成Verilog格式的信号列表
    #   signal_text = f"// 模块: {module_name}\n"
    #   signal_text += f"// 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    #   signal_text += "=" * 60 + "\n\n"
    #   
    #   # 模块定义开始
    #   signal_text += f"module {module_name} (\n"
    #   
    #   # 按分组组织信号
    #   grouped_ports = {}
    #   for port in self.ports_data:
    #       group_name = port.get('group', '未分组')
    #       if group_name not in grouped_ports:
    #           grouped_ports[group_name] = {'input': [], 'output': []}
    #       grouped_ports[group_name][port['direction']].append(port)
    #   
    #   # 生成端口列表（按分组）
    #   all_ports_text = []
    #   for group_name in sorted(grouped_ports.keys()):
    #       group_inputs = grouped_ports[group_name]['input']
    #       group_outputs = grouped_ports[group_name]['output']
    #       
    #       # 添加分组注释
    #       if group_name != '未分组':
    #           all_ports_text.append(f"    // {group_name}信号组")
    #       
    #       # 添加输入信号
    #       for i, port in enumerate(group_inputs):
    #           width_text = "" if port['width'] == 1 else f"[{port['width']-1}:0] "
    #           prefix = "  " if len(all_ports_text) == 0 else ", "
    #           suffix = f"  // {port.get('description', '')}" if port.get('description') else ""
    #           all_ports_text.append(f"{prefix}input  {width_text}{port['name']}{suffix}")
    #       
    #       # 添加输出信号
    #       for i, port in enumerate(group_outputs):
    #           width_text = "" if port['width'] == 1 else f"[{port['width']-1}:0] "
    #           prefix = "  " if len(all_ports_text) == 0 else ", "
    #           suffix = f"  // {port.get('description', '')}" if port.get('description') else ""
    #           all_ports_text.append(f"{prefix}output {width_text}{port['name']}{suffix}")
    #       
    #       # 添加空行分隔不同分组
    #       if group_name != list(grouped_ports.keys())[-1]:
    #           all_ports_text.append("")
    #   
    #   signal_text += "\n".join(all_ports_text)
    #   signal_text += "\n);\n\n"
    #   
    #   # 内部线网定义
    #   signal_text += "// 内部线网定义 (Internal Wires):\n"
    #   signal_text += "// " + "-" * 40 + "\n"
    #   
    #   # 按分组显示内部信号
    #   for group_name in sorted(grouped_ports.keys()):
    #       if group_name != '未分组':
    #           signal_text += f"// {group_name}组内部信号\n"
    #       
    #       for port in grouped_ports[group_name]['input'] + grouped_ports[group_name]['output']:
    #           if port['width'] > 1:
    #               signal_text += f"wire [{port['width']-1}:0] {port['name']}_internal;\n"
    #           else:
    #               signal_text += f"wire {port['name']}_internal;\n"
    #       signal_text += "\n"
    #   
    #   # 信号统计
    #   signal_text += "// 信号统计 (Signal Statistics):\n"
    #   signal_text += "// " + "-" * 40 + "\n"
    #   signal_text += f"// 总信号数: {len(self.ports_data)}\n"
    #   signal_text += f"// 分组数量: {len(grouped_ports)}\n"
    #   
    #   for group_name, ports in grouped_ports.items():
    #       total = len(ports['input']) + len(ports['output'])
    #       signal_text += f"// {group_name}: {total}个信号 ({len(ports['input'])}输入, {len(ports['output'])}输出)\n"
    #   
    #   signal_text += "\nendmodule\n"
    #   
    #   self.signal_preview.delete(1.0, tk.END)
    #   self.signal_preview.insert(1.0, signal_text)
    
    def update_signal_list(self):
        """更新信号列表预览"""
        if not self.ports_data:
            self.signal_preview.delete(1.0, tk.END)
            self.signal_preview.insert(1.0, "没有定义任何接口信号")
            return

        module_name = self.module_name_var.get()

        # 生成Verilog格式的信号列表
        signal_text = f"// 模块: {module_name}\n"
        signal_text += f"// 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        signal_text += "=" * 60 + "\n\n"

        # 分离输入输出信号
        input_signals = [p for p in self.ports_data if p['direction'] == 'input']
        output_signals = [p for p in self.ports_data if p['direction'] == 'output']

        # 计算最大宽度以便对齐
        def calculate_max_widths(signals):
            max_direction_len = len("input/output")
            max_width_len = 0
            max_name_len = 0

            for port in signals:
                # 方向+wire的长度
                direction_wire_len = len(f"{port['direction']} wire")
                max_direction_len = max(max_direction_len, direction_wire_len)

                # 位宽部分的长度
                if port['width'] > 1:
                    width_str_len = len(f"[{port['width']-1}:0]")
                else:
                    width_str_len = len("")  # 单比特不显示位宽
                max_width_len = max(max_width_len, width_str_len)

                # 信号名长度
                max_name_len = max(max_name_len, len(port['name']))

            return max_direction_len, max_width_len, max_name_len

        ## 输入信号
        #if input_signals:
        #    signal_text += "// 输入信号 (Input Signals):\n"
        #    signal_text += "// " + "-" * 60 + "\n"
#
        #    max_dir_len, max_width_len, max_name_len = calculate_max_widths(input_signals)
#
        #    for port in input_signals:
        #        direction_part = f"{port['direction']} wire"
        #        if port['width'] > 1:
        #            width_part = f"[{port['width']-1}:0]"
        #            # 格式: input wire [位宽] 信号名
        #            signal_text += f"{direction_part:<{max_dir_len}} {width_part:<{max_width_len}} {port['name']:<{max_name_len}} // {port.get('description', '')}\n"
        #        else:
        #            # 单比特信号，不显示位宽
        #            signal_text += f"{direction_part:<{max_dir_len}} {' ' * max_width_len} {port['name']:<{max_name_len}} // {port.get('description', '')}\n"
        #    signal_text += "\n"

        ## 输出信号
        #if output_signals:
        #    signal_text += "// 输出信号 (Output Signals):\n"
        #    signal_text += "// " + "-" * 60 + "\n"
#
        #    max_dir_len, max_width_len, max_name_len = calculate_max_widths(output_signals)
#
        #    for port in output_signals:
        #        direction_part = f"{port['direction']} wire"
        #        if port['width'] > 1:
        #            width_part = f"[{port['width']-1}:0]"
        #            # 格式: output wire [位宽] 信号名
        #            signal_text += f"{direction_part:<{max_dir_len}} {width_part:<{max_width_len}} {port['name']:<{max_name_len}} // {port.get('description', '')}\n"
        #        else:
        #            # 单比特信号，不显示位宽
        #            signal_text += f"{direction_part:<{max_dir_len}} {' ' * max_width_len} {port['name']:<{max_name_len}} // {port.get('description', '')}\n"
        #    signal_text += "\n"

        # 模块定义（优化对齐）
        signal_text += "// 模块定义 (Module Definition):\n"
        signal_text += "// " + "-" * 60 + "\n"
        signal_text += f"module {module_name} (\n"

        # 计算模块定义中所有端口的最大宽度
        max_dir_len, max_width_len, max_name_len = calculate_max_widths(self.ports_data)

        # 添加所有端口
        for i, port in enumerate(self.ports_data):
            prefix = "    "
            suffix = "," if i < len(self.ports_data) - 1 else ""
            #suffix = f" // {port.get('description', '')}" if port.get('description') else ""

            direction_part = f"{port['direction']} wire"
            if port['width'] > 1:
                width_part = f"[{port['width']-1}:0]"
                signal_text += f"{prefix} {direction_part:<{max_dir_len}} {width_part:<{max_width_len}} {port['name']:<{max_name_len}}{suffix}\n"
            else:
                # 单比特信号，不显示位宽
                signal_text += f"{prefix} {direction_part:<{max_dir_len}} {' ' * max_width_len} {port['name']:<{max_name_len}}{suffix}\n"

        signal_text += ");\n\n"

        ## 内部线网定义（新增）
        #signal_text += "// 内部线网定义 (Internal Wires):\n"
        #signal_text += "// " + "-" * 60 + "\n"
#
        ## 根据端口自动生成内部线网定义
        ## 这里可以添加一些启发式规则，比如根据信号名称生成内部线网
        ## 例如：输入信号可能需要连接到内部寄存器，输出信号可能需要从内部逻辑驱动
#
        ## 示例：为所有输出信号生成对应的内部寄存器
        #for port in output_signals:
        #    if port['width'] > 1:
        #        signal_text += f"reg [{port['width']-1}:0] {port['name']}_reg;  // {port.get('description', '')}寄存器\n"
        #    else:
        #        signal_text += f"reg {port['name']}_reg;  // {port.get('description', '')}寄存器\n"
#
        ## 示例：为可能需要的中转信号
        #if input_signals or output_signals:
        #    signal_text += "// 其他内部信号\n"
        #    # 可以根据需要添加更多内部信号
#
        #signal_text += "\n"
#
        ## 信号统计
        #signal_text += "// 信号统计 (Signal Statistics):\n"
        #signal_text += "// " + "-" * 60 + "\n"
        #signal_text += f"// 总信号数: {len(self.ports_data)}\n"
        #signal_text += f"// 输入信号: {len(input_signals)}\n"
        #signal_text += f"// 输出信号: {len(output_signals)}\n"

        ## 位宽统计
        #width_stats = {}
        #total_bits = 0
        #for port in self.ports_data:
        #    width = port['width']
        #    width_stats[width] = width_stats.get(width, 0) + 1
        #    total_bits += width
#
        #signal_text += f"// 总位宽: {total_bits} bits\n"
        #if width_stats:
        #    signal_text += "// 位宽分布:\n"
        #    for width in sorted(width_stats.keys()):
        #        signal_text += f"//   {width}位: {width_stats[width]}个\n"
#
        ## 添加建议的always块结构
        #signal_text += "\n// 建议的时序逻辑结构:\n"
        #signal_text += "// " + "-" * 60 + "\n"
        #signal_text += "always @(posedge clk or negedge rst_n) begin\n"
        #signal_text += "    if (!rst_n) begin\n"
        #signal_text += "        // 复位逻辑\n"
        #for port in output_signals:
        #    if port['width'] > 1:
        #        signal_text += f"        {port['name']}_reg <= {port['width']}'b0;\n"
        #    else:
        #        signal_text += f"        {port['name']}_reg <= 1'b0;\n"
        #signal_text += "    end\n"
        #signal_text += "    else begin\n"
        #signal_text += "        // 正常工作逻辑\n"
        #signal_text += "        // 在这里添加您的逻辑\n"
        #signal_text += "    end\n"
        #signal_text += "end\n\n"
#
        ## 输出分配
        #if output_signals:
        #    signal_text += "// 输出分配:\n"
        #    for port in output_signals:
        #        signal_text += f"assign {port['name']} = {port['name']}_reg;\n"
        #    signal_text += "\n"

        signal_text += "endmodule\n"

        self.signal_preview.delete(1.0, tk.END)
        self.signal_preview.insert(1.0, signal_text)   

    def export_signal_list(self):
        """导出信号列表到文件"""
        if not self.ports_data:
            messagebox.showwarning("警告", "没有定义任何接口信号")
            return
        
        filename = filedialog.asksaveasfilename(
            title="保存信号列表",
            defaultextension=".v",
            filetypes=[
                ("Verilog文件", "*.v"),
                ("文本文件", "*.txt"),
                ("所有文件", "*.*")
            ],
            initialfile=f"{self.module_name_var.get()}.v"
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.signal_preview.get(1.0, tk.END))
                messagebox.showinfo("成功", f"Verilog文件已保存到:\n{filename}")
            except Exception as e:
                messagebox.showerror("错误", f"保存文件时出错:\n{str(e)}")
    
    def save_diagram_image(self):
        """保存框图图片"""
        if not self.ports_data:
            messagebox.showwarning("警告", "没有生成任何框图")
            return
        
        # 尝试导入PIL库，如果未安装则提示
        try:
            from PIL import Image, ImageDraw, ImageTk
            has_pil = True
        except ImportError:
            has_pil = False
            messagebox.showwarning("PIL未安装", 
                "需要PIL库来保存图片。请安装Pillow库：\n"
                "pip install Pillow\n\n"
                "将尝试使用内置方法保存。")
        
        filename = filedialog.asksaveasfilename(
            title="保存框图图片",
            defaultextension=".png",
            filetypes=[
                ("PNG图片", "*.png"),
                ("JPEG图片", "*.jpg;*.jpeg"),
                ("所有文件", "*.*")
            ],
            initialfile=f"{self.module_name_var.get()}_diagram.png"
        )
        
        if not filename:
            return
        
        try:
            if has_pil:
                # 使用PIL保存高质量图片
                from PIL import ImageGrab
                
                # 获取画布的位置和尺寸
                x = self.diagram_canvas.winfo_rootx()
                y = self.diagram_canvas.winfo_rooty()
                width = self.diagram_canvas.winfo_width()
                height = self.diagram_canvas.winfo_height()
                
                # 截图并保存
                img = ImageGrab.grab(bbox=(x, y, x+width, y+height))
                img.save(filename)
                messagebox.showinfo("成功", f"框图图片已保存到:\n{filename}")
            else:
                # 使用tkinter内置的postscript方法（质量较差）
                self.diagram_canvas.postscript(file=filename.replace('.png', '.ps'), colormode='color')
                messagebox.showinfo("成功", 
                    f"框图已保存为PostScript文件:\n{filename.replace('.png', '.ps')}\n\n"
                    f"建议安装Pillow库以获得更好的PNG/JPEG输出。")
        except Exception as e:
            messagebox.showerror("错误", f"保存图片时出错:\n{str(e)}")
    
    def save_json_file(self):
        """保存JSON文件"""
        if not self.ports_data:
            messagebox.showwarning("警告", "没有定义任何接口")
            return
        
        filename = filedialog.asksaveasfilename(
            title="保存JSON文件",
            defaultextension=".json",
            filetypes=[
                ("JSON文件", "*.json"),
                ("所有文件", "*.*")
            ],
            initialfile=f"{self.module_name_var.get()}_spec.json"
        )
        
        if filename:
            try:
                spec = {
                    "module_name": self.module_name_var.get(),
                    "generated_time": datetime.now().isoformat(),
                    "ports": self.ports_data
                }
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(spec, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("成功", f"JSON文件已保存到:\n{filename}")
            except Exception as e:
                messagebox.showerror("错误", f"保存文件时出错:\n{str(e)}")
    
    def show_statistics(self):
        """显示统计信息"""
        if not self.ports_data:
            messagebox.showinfo("统计信息", "没有定义任何接口")
            return
        
        input_signals = [p for p in self.ports_data if p['direction'] == 'input']
        output_signals = [p for p in self.ports_data if p['direction'] == 'output']
        
        # 计算位宽总和
        total_bits = sum(p['width'] for p in self.ports_data)
        input_bits = sum(p['width'] for p in input_signals)
        output_bits = sum(p['width'] for p in output_signals)
        
        stats_text = f"模块: {self.module_name_var.get()}\n"
        stats_text += "=" * 40 + "\n\n"
        stats_text += f"总接口数: {len(self.ports_data)}\n"
        stats_text += f"输入接口: {len(input_signals)}\n"
        stats_text += f"输出接口: {len(output_signals)}\n\n"
        stats_text += f"总位宽: {total_bits} bits\n"
        stats_text += f"输入位宽: {input_bits} bits\n"
        stats_text += f"输出位宽: {output_bits} bits\n\n"
        
        # 位宽分布
        stats_text += "位宽分布:\n"
        width_counts = {}
        for port in self.ports_data:
            width = port['width']
            width_counts[width] = width_counts.get(width, 0) + 1
        
        for width in sorted(width_counts.keys()):
            stats_text += f"  {width}位: {width_counts[width]}个\n"
        
        messagebox.showinfo("统计信息", stats_text)
    
    def generate_diagram(self):
        try:
            spec = {
                "module_name": self.module_name_var.get(),
                "ports": self.ports_data
            }
            self.draw_diagram(spec)
        except Exception as e:
            messagebox.showerror("错误", f"生成框图时出错: {str(e)}")

    def draw_diagram(self, spec):
        """绘制框图（按分组布局）"""
        self.diagram_canvas.delete("all")
        canvas_width = self.diagram_canvas.winfo_width()
        canvas_height = self.diagram_canvas.winfo_height()
        
        if canvas_width <= 10 or canvas_height <= 10:
            return
        
        theme = self.theme_var.get()
        colors = self.get_theme_colors(theme)
        
        # 计算模块高度
        box_width = self.FIXED_MODULE_WIDTH
        
        # 按分组组织端口
        grouped_ports = {}
        for i, port in enumerate(self.ports_data):
            group_name = port.get('group', '未分组')
            if group_name not in grouped_ports:
                grouped_ports[group_name] = {'input': [], 'output': []}
            grouped_ports[group_name][port['direction']].append((i, port))
        
        # 计算总分组数
        total_groups = len(grouped_ports)
        if total_groups == 0:
            box_height = self.MIN_MODULE_HEIGHT
        else:
            box_height = self.TITLE_HEIGHT + total_groups * self.PORT_SPACING + self.VERTICAL_MARGIN * 2
            box_height = max(box_height, self.MIN_MODULE_HEIGHT)
        
        # 居中显示模块
        box_x = (canvas_width - box_width) // 2
        box_y = (canvas_height - box_height) // 2
        
        # 更新尺寸显示
        self.size_label.config(text=f"模块尺寸: {box_width}×{box_height} (分组: {total_groups})")
        
        # 绘制模块外框
        self.draw_module_box(box_x, box_y, box_width, box_height, colors)
        
        # 绘制模块名称
        self.draw_module_title(box_x, box_y, box_width, box_height, spec["module_name"], colors)
        
        # 按分组绘制端口
        self.draw_ports_by_group(box_x, box_y, box_width, box_height, grouped_ports, colors)
    
    def draw_ports_by_group(self, box_x, box_y, box_width, box_height, grouped_ports, colors):
        """按分组绘制端口"""
        content_top = box_y + self.VERTICAL_MARGIN
        content_height = box_height - self.VERTICAL_MARGIN * 2
        total_groups = len(grouped_ports)
        
        if total_groups == 0:
            return
        
        # 计算每组的高度
        group_height = content_height / total_groups
        current_y = content_top + group_height / 2
        
        for group_name, ports in grouped_ports.items():
            
            # 绘制输入端口（同组水平对齐）
            input_ports = ports['input']
            output_ports = ports['output']
            
            # 计算同组内端口数量
            group_port_count = max(len(input_ports), len(output_ports))
            if group_port_count > 0:
                port_spacing = min(group_height * 0.8 / group_port_count, self.PORT_SPACING)
                start_y = current_y - (group_port_count - 1) * port_spacing / 2
                
                # 绘制输入端口
                for i, (index, port) in enumerate(input_ports):
                    y_pos = start_y + i * port_spacing
                    self.draw_single_port(box_x, y_pos, port, 'input', colors, group_name)
                
                # 绘制输出端口
                for i, (index, port) in enumerate(output_ports):
                    y_pos = start_y + i * port_spacing
                    self.draw_single_port(box_x + box_width, y_pos, port, 'output', colors, group_name)
            
            current_y += group_height
    
    def draw_single_port(self, x, y, port, direction, colors, group_name):
        """绘制单个端口"""
        port_text = port['name']
        if port['width'] > 1:
            port_text = f"{port['name']}[{port['width']-1}:0]"
        
        color = colors["input_color"] if direction == 'input' else colors["output_color"]
        anchor = tk.E if direction == 'input' else tk.W
        line_start = x
        line_end = x + (self.connection_line_length if direction == 'output' else -self.connection_line_length)
        text_x = line_end + (self.text_offset_from_line if direction == 'output' else -self.text_offset_from_line)
        
        # 端口文本
        self.diagram_canvas.create_text(
            text_x, y + self.text_y_offset,
            text=port_text,
            anchor=anchor,
            font=('Consolas', 9, 'bold'),
            fill=color,
            tags=f"{direction}_{group_name}_{port['name']}"
        )
        
        # 连接线和箭头
        arrow_direction = tk.LAST if direction == 'output' else tk.FIRST
        self.diagram_canvas.create_line(
            line_start, y, line_end, y,
            fill=color, width=self.line_width,
            arrow=arrow_direction, arrowshape=self.arrow_size,
            tags=f"{direction}_line_{group_name}_{port['name']}"
        )
    
    def get_theme_colors(self, theme):
        """获取主题颜色（保持不变）"""
        # 原有代码...
        themes = {
            "modern": {
                "bg": "#050505", "module_bg": "#f8f9fa", "module_border": "#050505",
                "title_color": "#050505", "text_color": "#050505",
                "input_color": "#050505", "output_color": "#050505",
                "line_color": "#050505", "highlight": "#050505"
            },
            "classic": {
                "bg": "#f5f5f5", "module_bg": "#e9ecef", "module_border": "#343a40",
                "title_color": "#212529", "text_color": "#212529", 
                "input_color": "#007bff", "output_color": "#e83e8c",
                "line_color": "#616466", "highlight": "#fd7e14"
            },
            "minimal": {
                "bg": "#ffffff", "module_bg": "#ffffff", "module_border": "#dee2e6",
                "title_color": "#000000", "text_color": "#000000",
                "input_color": "#000000", "output_color": "#000000", 
                "line_color": "#adb5bd", "highlight": "#868e96"
            },
            "dark": {
                "bg": "#2b2b2b", "module_bg": "#3c3f41", "module_border": "#555555",
                "title_color": "#ffffff", "text_color": "#cccccc",
                "input_color": "#6a8759", "output_color": "#cc7832",
                "line_color": "#808080", "highlight": "#6897bb"
            }
        }
        return themes.get(theme, themes["modern"])

    def draw_module_box(self, x, y, width, height, colors):
        # 模块背景
        self.diagram_canvas.create_rectangle(
            x, y, x + width, y + height,
            fill=colors["module_bg"], outline=colors["module_border"],
            width=3, tags="module"
        )
        
        # 添加阴影效果
        if self.theme_var.get() != "minimal":
            self.diagram_canvas.create_rectangle(
                x + 4, y + 4, x + width + 4, y + height + 4,
                fill="#808080", outline="", tags="shadow"
            )
            self.diagram_canvas.tag_lower("shadow")
    
    def draw_module_title(self, x, y, width, height, title, colors):
        """将模块名称置于模块中间"""
        # 计算模块中心点
        center_x = x + width // 2
        center_y = y + height // 2
        
        # 在中心点绘制模块名称
        self.diagram_canvas.create_text(
            center_x, center_y,
            text=title.upper(),
            font=('Arial', 14, 'bold'),
            fill=colors["title_color"],
            anchor=tk.CENTER,
            tags="module_title"
        )
    
    def draw_ports(self, box_x, box_y, box_width, box_height, ports, colors):
        input_ports = [p for p in ports if p["direction"] == "input"]
        output_ports = [p for p in ports if p["direction"] == "output"]
        
        # 计算起始Y坐标（从模块顶部开始）
        content_top = box_y + self.VERTICAL_MARGIN
        
        # 计算端口绘制区域高度（减去上下边距）
        content_height = box_height - self.VERTICAL_MARGIN * 2
        
        # 计算端口数量
        max_ports = max(len(input_ports), len(output_ports))
        
        if max_ports == 0:
            return
        
        # 计算总端口所需高度
        total_port_height = max_ports * self.PORT_SPACING
        
        # 如果端口区域高度大于内容区域高度，减小端口间距
        if total_port_height > content_height:
            # 重新计算端口间距
            port_spacing = content_height / max_ports
            total_port_height = max_ports * port_spacing
        else:
            port_spacing = self.PORT_SPACING
        
        # 计算顶部边距，使端口在内容区域垂直居中
        top_margin = (content_height - total_port_height) / 2
        start_y = content_top + top_margin + port_spacing / 2
        
        # 绘制输入端口
        y_pos = start_y
        for i, port in enumerate(input_ports):
            if i >= max_ports:  # 防止索引超出范围
                break
                
            port_text = f"{port['name']}[{port['width']-1}:0]"
            if port['width'] == 1:
                port_text = f"{port['name']}"
            
            # 端口文本（在连接线左侧）
            self.diagram_canvas.create_text(
                box_x - self.connection_line_length - self.text_offset_from_line, 
                y_pos + self.text_y_offset,
                text=port_text,
                anchor=tk.E,
                font=('Consolas', 10, 'bold'),
                fill=colors["input_color"],
                tags=f"input_{i}"
            )
            
            # 连接线和箭头
            self.diagram_canvas.create_line(
                box_x - self.connection_line_length, y_pos - 2,
                box_x, y_pos - 2,
                fill=colors["input_color"], width=self.line_width,
                arrow=tk.LAST, arrowshape=self.arrow_size,
                tags=f"input_line_{i}"
            )
            
            y_pos += port_spacing
        
        # 绘制输出端口
        y_pos = start_y
        for i, port in enumerate(output_ports):
            if i >= max_ports:  # 防止索引超出范围
                break
                
            port_text = f"{port['name']}[{port['width']-1}:0]"
            if port['width'] == 1:
                port_text = f"{port['name']}"
            
            # 端口文本（在连接线右侧）
            self.diagram_canvas.create_text(
                box_x + box_width + self.connection_line_length + self.text_offset_from_line, 
                y_pos + self.text_y_offset,
                text=port_text,
                anchor=tk.W,
                font=('Consolas', 10, 'bold'),
                fill=colors["output_color"],
                tags=f"output_{i}"
            )
            
            # 连接线和箭头
            self.diagram_canvas.create_line(
                box_x + box_width, y_pos - 2,
                box_x + box_width + self.connection_line_length, y_pos - 2,
                fill=colors["output_color"], width=self.line_width,
                arrow=tk.LAST, arrowshape=self.arrow_size,
                tags=f"output_line_{i}"
            )
            
            y_pos += port_spacing

class PortDialog:
    def __init__(self, parent, title, initial_data=None, groups=None):
        self.result = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("350x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.dialog.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.dialog.winfo_height()) // 2
        self.dialog.geometry(f"+{x}+{y}")
        
        self.create_widgets(initial_data, groups or [])
        self.dialog.wait_window()
    
    def create_widgets(self, initial_data, groups):
        main_frame = ttk.Frame(self.dialog, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 接口名称
        ttk.Label(main_frame, text="接口名称:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.name_var = tk.StringVar(value=initial_data['name'] if initial_data else "signal")
        ttk.Entry(main_frame, textvariable=self.name_var, width=20).grid(row=0, column=1, sticky=tk.EW, pady=5, padx=(10,0))
        
        # 方向选择
        ttk.Label(main_frame, text="方向:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.direction_var = tk.StringVar(value=initial_data['direction'] if initial_data else "input")
        direction_frame = ttk.Frame(main_frame)
        direction_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=(10,0))
        ttk.Radiobutton(direction_frame, text="输入端口", variable=self.direction_var, value="input").pack(side=tk.LEFT)
        ttk.Radiobutton(direction_frame, text="输出端口", variable=self.direction_var, value="output").pack(side=tk.LEFT, padx=(10,0))
        
        # 位宽
        ttk.Label(main_frame, text="位宽:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.width_var = tk.StringVar(value=str(initial_data['width']) if initial_data else "1")
        width_frame = ttk.Frame(main_frame)
        width_frame.grid(row=2, column=1, sticky=tk.W, pady=5, padx=(10,0))
        ttk.Entry(width_frame, textvariable=self.width_var, width=8).pack(side=tk.LEFT)
        ttk.Label(width_frame, text="位").pack(side=tk.LEFT, padx=(5,0))
        
        # 分组选择
        ttk.Label(main_frame, text="分组:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.group_var = tk.StringVar(value=initial_data.get('group', '未分组') if initial_data else '未分组')
        group_combo = ttk.Combobox(main_frame, textvariable=self.group_var, values=groups + ['未分组'], width=18)
        group_combo.grid(row=3, column=1, sticky=tk.W, pady=5, padx=(10,0))
        
        # 描述
        ttk.Label(main_frame, text="描述:").grid(row=4, column=0, sticky=tk.NW, pady=5)
        self.desc_text = scrolledtext.ScrolledText(main_frame, width=25, height=4)
        self.desc_text.grid(row=4, column=1, sticky=tk.EW, pady=5, padx=(10,0))
        
        if initial_data and 'description' in initial_data:
            self.desc_text.insert('1.0', initial_data['description'])
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=2, pady=10)
        
        ttk.Button(button_frame, text="✅ 确定", command=self.ok).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="❌ 取消", command=self.cancel).pack(side=tk.LEFT, padx=10)
        
        main_frame.columnconfigure(1, weight=1)
    
    def ok(self):
        name = self.name_var.get().strip()
        width_str = self.width_var.get().strip()
        group = self.group_var.get().strip()
        
        if not name:
            messagebox.showerror("错误", "接口名称不能为空")
            return
        
        try:
            width = int(width_str)
            if width <= 0:
                raise ValueError("位宽必须大于0")
        except ValueError:
            messagebox.showerror("错误", "位宽必须是正整数")
            return
        
        self.result = {
            'name': name,
            'direction': self.direction_var.get(),
            'width': width,
            'group': group,
            'description': self.desc_text.get('1.0', tk.END).strip()
        }
        self.dialog.destroy()
    
    def cancel(self):
        self.dialog.destroy()


class GroupDialog:
    def __init__(self, parent, title, groups):
        self.result = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("300x150")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.dialog.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.dialog.winfo_height()) // 2
        self.dialog.geometry(f"+{x}+{y}")
        
        self.create_widgets(groups)
        self.dialog.wait_window()
    
    def create_widgets(self, groups):
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="选择分组:").pack(pady=5)
        
        self.group_var = tk.StringVar(value=groups[0] if groups else '未分组')
        group_combo = ttk.Combobox(main_frame, textvariable=self.group_var, values=groups, width=20)
        group_combo.pack(pady=5)
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="✅ 确定", command=self.ok).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="❌ 取消", command=self.cancel).pack(side=tk.LEFT, padx=10)
    
    def ok(self):
        self.result = self.group_var.get()
        self.dialog.destroy()
    
    def cancel(self):
        self.dialog.destroy()


class GroupManagerDialog:
    def __init__(self, parent, groups, callback):
        self.groups = groups.copy()
        self.callback = callback
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("分组管理")
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.dialog.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.dialog.winfo_height()) // 2
        self.dialog.geometry(f"+{x}+{y}")
        
        self.create_widgets()
        self.dialog.wait_window()
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.dialog, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 分组列表
        ttk.Label(main_frame, text="分组列表:").pack(anchor=tk.W, pady=(0, 5))
        
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.group_listbox = tk.Listbox(list_frame, height=8)
        self.group_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, command=self.group_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.group_listbox.config(yscrollcommand=scrollbar.set)
        
        # 刷新分组列表
        self.refresh_group_list()
        
        # 分组操作按钮
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="➕ 新建分组", command=self.add_group).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="✏️ 重命名", command=self.rename_group).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="🗑️ 删除分组", command=self.delete_group).pack(side=tk.LEFT, padx=2)
        
        # 确定取消按钮
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(action_frame, text="✅ 应用", command=self.apply).pack(side=tk.LEFT, padx=10)
        ttk.Button(action_frame, text="❌ 取消", command=self.cancel).pack(side=tk.LEFT, padx=10)
    
    def refresh_group_list(self):
        self.group_listbox.delete(0, tk.END)
        for group_name, indices in self.groups.items():
            count = len(indices)
            self.group_listbox.insert(tk.END, f"{group_name} ({count}个信号)")
    
    def add_group(self):
        dialog = tk.simpledialog.askstring("新建分组", "请输入分组名称:")
        if dialog and dialog.strip():
            group_name = dialog.strip()
            if group_name not in self.groups:
                self.groups[group_name] = []
                self.refresh_group_list()
    
    def rename_group(self):
        selection = self.group_listbox.curselection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要重命名的分组")
            return
        
        old_name = list(self.groups.keys())[selection[0]]
        new_name = tk.simpledialog.askstring("重命名分组", "请输入新的分组名称:", initialvalue=old_name)
        if new_name and new_name.strip() and new_name != old_name:
            self.groups[new_name] = self.groups.pop(old_name)
            self.refresh_group_list()
    
    def delete_group(self):
        selection = self.group_listbox.curselection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要删除的分组")
            return
        
        group_name = list(self.groups.keys())[selection[0]]
        if messagebox.askyesno("确认删除", f"确定要删除分组 '{group_name}' 吗？\n该分组中的信号将移动到'未分组'。"):
            # 将信号移动到未分组
            if '未分组' not in self.groups:
                self.groups['未分组'] = []
            self.groups['未分组'].extend(self.groups[group_name])
            del self.groups[group_name]
            self.refresh_group_list()
    
    def apply(self):
        self.callback(self.groups)
        self.dialog.destroy()
    
    def cancel(self):
        self.dialog.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ModuleDiagramGenerator(root)
    root.mainloop()