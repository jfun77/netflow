import sys
import subprocess
import tkinter as tk
from tkinter import scrolledtext, messagebox
from tkinter import ttk
import threading
import time


try:
    import requests
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
    import requests

def run_command(command):
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return result.stdout + result.stderr
    except Exception as e:
        return f"Error: {str(e)}\n"

def animate_status(progress_label, tool_name, stop_event):
    """Animate status messages with rotating indicators"""
    messages = {
        'Ping': ['🟢 Sending ICMP packets...', '📡 Waiting for replies...', '⏱️ Calculating response times...'],
        'Traceroute': ['🛤️ Tracing network path...', '🔍 Discovering hops...', '📊 Mapping route...'],
        'NSLookup': ['🔍 Querying DNS servers...', '📋 Resolving domain...', '🌐 Fetching records...'],
        'IPConfig': ['💻 Reading network config...', '🔧 Gathering interface data...', '📋 Compiling results...'],
        'External IP': ['🌐 Contacting IP service...', '📡 Fetching public IP...', '✅ Retrieving address...'],
        'Pathping': ['🛣️ Starting path analysis...', '📊 Testing connectivity...', '⏱️ Measuring latency...']
    }
    
    tool_messages = messages.get(tool_name, ['⚙️ Processing...', '🔄 Working...', '⏳ Please wait...'])
    idx = 0
    
    while not stop_event.is_set():
        progress_label.config(text=tool_messages[idx % len(tool_messages)])
        idx += 1
        time.sleep(1.2)

def run_with_progress(command, message, result_text, progress_bar, progress_label):
    progress_bar.pack(pady=(5,10))
    progress_bar.start()
    
    # Start animated status
    stop_event = threading.Event()
    status_thread = threading.Thread(target=animate_status, args=(progress_label, message, stop_event), daemon=True)
    status_thread.start()
    
    result = run_command(command)
    
    # Stop animation
    stop_event.set()
    progress_label.config(text=f"✅ {message} completed!")
    
    result_text.insert(tk.END, result)
    result_text.see(tk.END)
    progress_bar.stop()
    progress_bar.pack_forget()
    
    # Reset status after delay
    progress_label.after(2000, lambda: progress_label.config(text="Ready"))

def run_network_tool(tool_name, command, result_text, progress_bar, progress_label, host=None):
    header = f"--- {tool_name}" + (f" for {host}" if host else "") + " ---\n"
    result_text.insert(tk.END, f"\n\n{header}")
    result_text.see(tk.END)
    run_with_progress(command, tool_name, result_text, progress_bar, progress_label)

def get_commands():
    is_win = sys.platform == 'win32'
    return {
        'ping': lambda h: f"ping {'-n' if is_win else '-c'} 4 {h}",
        'tracert': lambda h: f"{'tracert' if is_win else 'traceroute'} {h}",
        'nslookup': lambda h: f"nslookup {h}",
        'ipconfig': lambda h: "ipconfig /all" if is_win else "ifconfig -a",
        'pathping': lambda h: f"pathping {h}" if is_win else None
    }

def external_ip(result_text, progress_bar, progress_label):
    result_text.insert(tk.END, "\n\n--- External IP ---\n")
    progress_bar.pack(pady=(5,10))
    progress_bar.start()
    
    # Start animated status
    stop_event = threading.Event()
    status_thread = threading.Thread(target=animate_status, args=(progress_label, 'External IP', stop_event), daemon=True)
    status_thread.start()
    
    try:
        response = requests.get("https://api.ipify.org?format=text", timeout=10)
        result_text.insert(tk.END, f"External IP: {response.text}\n")
    except Exception as e:
        result_text.insert(tk.END, f"Error: {e}\n")
    finally:
        # Stop animation
        stop_event.set()
        progress_label.config(text="✅ External IP completed!")
        progress_bar.stop()
        progress_bar.pack_forget()
        progress_label.after(2000, lambda: progress_label.config(text="Ready"))
        result_text.see(tk.END)



def run_all_tools(host, result_text, progress_bar, progress_label, buttons):
    if not host:
        messagebox.showwarning("Input Error", "Please enter a host.")
        return
    
    for btn in buttons:
        btn.config(state='disabled')
    
    result_text.delete(1.0, tk.END)
    
    # Show overall progress
    progress_bar.pack(pady=(5,10))
    progress_bar.start()
    progress_label.config(text="🚀 Starting comprehensive network analysis...")
    time.sleep(1)
    
    commands = get_commands()
    tool_count = len([t for t in commands.items() if t[0] != 'pathping' or sys.platform == 'win32']) + 1  # +1 for external IP
    current_tool = 0
    
    for tool, cmd_func in commands.items():
        if tool == 'pathping' and sys.platform != 'win32':
            continue
        current_tool += 1
        progress_label.config(text=f"📊 Running test {current_tool}/{tool_count}: {tool.title()}")
        time.sleep(0.5)
        
        cmd = cmd_func(host) if tool in ['ping', 'tracert', 'nslookup', 'pathping'] else cmd_func(None)
        if cmd:
            run_network_tool(tool.title(), cmd, result_text, progress_bar, progress_label, host if tool != 'ipconfig' else None)
    
    current_tool += 1
    progress_label.config(text=f"📊 Running test {current_tool}/{tool_count}: External IP")
    time.sleep(0.5)
    external_ip(result_text, progress_bar, progress_label)
    
    progress_bar.stop()
    progress_bar.pack_forget()
    progress_label.config(text="🎉 All network tests completed successfully!")
    progress_label.after(3000, lambda: progress_label.config(text="Ready"))
    
    for btn in buttons:
        btn.config(state='normal')

def copy_all_text(result_text):
    """Copy all text from the result area to clipboard"""
    try:
        content = result_text.get(1.0, tk.END)
        result_text.clipboard_clear()
        result_text.clipboard_append(content)
        messagebox.showinfo("Success", "All text copied to clipboard!")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to copy text: {str(e)}")

def clear_all_text(result_text):
    """Clear all text from the result area"""
    result_text.delete(1.0, tk.END)

def update_host_history(host, host_combobox):
    """Update host history with new entry"""
    if host and host not in host_combobox['values']:
        current_values = list(host_combobox['values'])
        current_values.insert(0, host)
        host_combobox['values'] = current_values[:5]  # Keep only last 5

def create_network_tools_tab(tab):
    style = ttk.Style()
    style.theme_use('clam')
    
    # Compact styling
    style.configure('Title.TLabel', font=('Segoe UI', 12, 'bold'), foreground='#2c3e50')
    style.configure('Custom.TButton', font=('Segoe UI', 8), padding=(5, 3))
    style.configure('Action.TButton', font=('Segoe UI', 9), padding=(8, 5))
    style.configure('Host.TCombobox', font=('Segoe UI', 9))
    
    style.map('Custom.TButton', background=[('active', '#3498db')], foreground=[('active', 'white')])
    style.map('Action.TButton', background=[('active', '#e74c3c')], foreground=[('active', 'white')])
    
    icons = {"Ping": "🟢", "Traceroute": "📡", "NSLookup": "🔍", "IPConfig": "💻", "External IP": "🌐", "Pathping": "📶", "Run All Tools": "🚀", "Copy All": "📋", "Clear": "🗑️"}
    
    # Logo and title section
    header_frame = ttk.Frame(tab, padding=(10, 8))
    header_frame.pack(fill='x')
    
    # Display title without logo
    ttk.Label(header_frame, text="🌐 Infor NetFlow Tools", style='Title.TLabel').pack()
    
    # Compact host input
    host_frame = ttk.LabelFrame(tab, text=" Host ", padding=8)
    host_frame.pack(fill='x', padx=10, pady=(0,8))
    host_entry = ttk.Combobox(host_frame, width=40, style='Host.TCombobox')
    host_entry.pack(fill='x')
    
    # Compact tools section
    tools_frame = ttk.LabelFrame(tab, text=" Tools ", padding=8)
    tools_frame.pack(fill='x', padx=10, pady=(0,8))
    button_frame = ttk.Frame(tools_frame)
    button_frame.pack()    
    # Compact results section
    results_frame = ttk.LabelFrame(tab, text=" Output ", padding=8)
    results_frame.pack(fill='both', expand=True, padx=10, pady=(0,8))
    
    result_text = scrolledtext.ScrolledText(results_frame, width=80, height=12, 
                                          font=("Consolas", 9), 
                                          bg='#2c3e50', fg='#ecf0f1',
                                          insertbackground='#ecf0f1',
                                          selectbackground='#3498db')
    result_text.pack(fill='both', expand=True)
    
    # Compact status section
    status_frame = ttk.Frame(tab, padding=(10, 5))
    status_frame.pack(fill='x')
    
    progress_label = ttk.Label(status_frame, text="Ready", font=('Segoe UI', 9), foreground='#27ae60')
    progress_label.pack()
    
    progress_bar = ttk.Progressbar(status_frame, length=400, mode="indeterminate")
    progress_bar.pack(pady=(3,0))
    progress_bar.pack_forget()
    
    commands = get_commands()
    buttons = []
    
    def create_tool_command(tool, cmd_func):
        def cmd():
            host = host_entry.get().strip()
            if tool in ['ping', 'tracert', 'nslookup', 'pathping'] and not host:
                messagebox.showwarning("Input Error", "Please enter a host.")
                return
            if tool == 'pathping' and sys.platform != 'win32':
                messagebox.showinfo("Info", "Pathping is only available on Windows.")
                return
            if host and tool in ['ping', 'tracert', 'nslookup', 'pathping']:
                update_host_history(host, host_entry)
            command = cmd_func(host) if tool in ['ping', 'tracert', 'nslookup', 'pathping'] else cmd_func(None)
            run_network_tool(tool.title(), command, result_text, progress_bar, progress_label, host if tool != 'ipconfig' else None)
        return cmd
    
    tool_names = ["Ping", "Traceroute", "NSLookup", "IPConfig", "Pathping"]
    for idx, tool in enumerate(['ping', 'tracert', 'nslookup', 'ipconfig', 'pathping']):
        btn = ttk.Button(button_frame, text=f"{icons[tool_names[idx]]} {tool_names[idx]}", width=18, style='Custom.TButton',
                        command=lambda c=create_tool_command(tool, commands[tool]): threading.Thread(target=c, daemon=True).start())
        btn.grid(row=idx//3, column=idx%3, padx=3, pady=3, sticky='ew')
        buttons.append(btn)
    
    ext_ip_btn = ttk.Button(button_frame, text=f"{icons['External IP']} External IP", width=18, style='Custom.TButton',
                           command=lambda: threading.Thread(target=lambda: external_ip(result_text, progress_bar, progress_label), daemon=True).start())
    ext_ip_btn.grid(row=1, column=2, padx=3, pady=3, sticky='ew')
    buttons.append(ext_ip_btn)
    
    for i in range(3):
        button_frame.columnconfigure(i, weight=1)
    
    # Compact action section
    action_frame = ttk.LabelFrame(tab, text=" Actions ", padding=8)
    action_frame.pack(fill='x', padx=10, pady=(0,10))
    
    def run_all_with_history():
        host = host_entry.get().strip()
        if host:
            update_host_history(host, host_entry)
        threading.Thread(target=lambda: run_all_tools(host, result_text, progress_bar, progress_label, buttons), daemon=True).start()
    
    run_all_btn = ttk.Button(action_frame, text=f"{icons['Run All Tools']} Run All Tests", 
                            style='Action.TButton', command=run_all_with_history)
    run_all_btn.pack(pady=(0,5), fill='x')
    
    utility_frame = ttk.Frame(action_frame)
    utility_frame.pack(fill='x')
    
    copy_btn = ttk.Button(utility_frame, text=f"{icons['Copy All']} Copy", width=15, style='Custom.TButton',
                         command=lambda: copy_all_text(result_text))
    copy_btn.pack(side='left', padx=(0,5), fill='x', expand=True)
    
    clear_btn = ttk.Button(utility_frame, text=f"{icons['Clear']} Clear", width=15, style='Custom.TButton',
                          command=lambda: clear_all_text(result_text))
    clear_btn.pack(side='right', fill='x', expand=True)

def create_ping_monitor_tab(tab):
    import re
    from datetime import datetime
    
    # Monitor state
    monitor_state = {'running': False, 'thread': None}
    
    # Header
    header_frame = ttk.Frame(tab, padding=(10, 8))
    header_frame.pack(fill='x')
    ttk.Label(header_frame, text="📊 Real-Time Ping Monitor", font=('Segoe UI', 12, 'bold'), foreground='#2c3e50').pack()
    
    # Controls
    control_frame = ttk.LabelFrame(tab, text=" Monitor Settings ", padding=8)
    control_frame.pack(fill='x', padx=10, pady=(0,8))
    
    input_frame = ttk.Frame(control_frame)
    input_frame.pack(fill='x')
    
    ttk.Label(input_frame, text="Host:").pack(side='left', padx=(0,5))
    host_entry = ttk.Entry(input_frame, width=30)
    host_entry.pack(side='left', padx=(0,10))
    
    ttk.Label(input_frame, text="Interval (sec):").pack(side='left', padx=(0,5))
    interval_var = tk.StringVar(value="1")
    interval_entry = ttk.Entry(input_frame, textvariable=interval_var, width=5)
    interval_entry.pack(side='left', padx=(0,10))
    
    # Status display
    status_frame = ttk.Frame(control_frame)
    status_frame.pack(fill='x', pady=(8,0))
    
    status_label = ttk.Label(status_frame, text="Status: Stopped", font=('Segoe UI', 9), foreground='#e74c3c')
    status_label.pack(side='left')
    
    stats_label = ttk.Label(status_frame, text="", font=('Segoe UI', 9))
    stats_label.pack(side='right')
    
    # Results
    results_frame = ttk.LabelFrame(tab, text=" Ping Results ", padding=8)
    results_frame.pack(fill='both', expand=True, padx=10, pady=(0,8))
    
    result_text = scrolledtext.ScrolledText(results_frame, width=80, height=15,
                                          font=("Consolas", 9),
                                          bg='#2c3e50', fg='#ecf0f1')
    result_text.pack(fill='both', expand=True)
    
    # Statistics
    stats = {'sent': 0, 'received': 0, 'lost': 0, 'min_time': float('inf'), 'max_time': 0, 'total_time': 0}
    
    def ping_monitor():
        host = host_entry.get().strip()
        try:
            interval = float(interval_var.get())
        except:
            interval = 1.0
            
        if not host:
            return
            
        is_win = sys.platform == 'win32'
        cmd = f"ping {'-n' if is_win else '-c'} 1 {host}"
        
        while monitor_state['running']:
            try:
                start_time = datetime.now()
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
                
                stats['sent'] += 1
                timestamp = start_time.strftime("%H:%M:%S")
                
                if result.returncode == 0:
                    # Parse ping time
                    if is_win:
                        match = re.search(r'time[<=](\d+)ms', result.stdout)
                    else:
                        match = re.search(r'time=(\d+\.?\d*)\s*ms', result.stdout)
                    
                    if match:
                        ping_time = float(match.group(1))
                        stats['received'] += 1
                        stats['total_time'] += ping_time
                        stats['min_time'] = min(stats['min_time'], ping_time)
                        stats['max_time'] = max(stats['max_time'], ping_time)
                        
                        result_text.insert(tk.END, f"[{timestamp}] {host}: time={ping_time}ms ✅\n")
                        result_text.tag_add("success", f"{result_text.index(tk.END)}-2l", f"{result_text.index(tk.END)}-1l")
                        result_text.tag_config("success", foreground="#27ae60")
                    else:
                        stats['received'] += 1
                        result_text.insert(tk.END, f"[{timestamp}] {host}: Reply received ✅\n")
                else:
                    stats['lost'] += 1
                    result_text.insert(tk.END, f"[{timestamp}] {host}: Request timed out ❌\n")
                    result_text.tag_add("error", f"{result_text.index(tk.END)}-2l", f"{result_text.index(tk.END)}-1l")
                    result_text.tag_config("error", foreground="#e74c3c")
                
                # Update statistics
                loss_pct = (stats['lost'] / stats['sent']) * 100 if stats['sent'] > 0 else 0
                avg_time = stats['total_time'] / stats['received'] if stats['received'] > 0 else 0
                min_time = stats['min_time'] if stats['min_time'] != float('inf') else 0
                
                stats_text = f"Sent: {stats['sent']} | Received: {stats['received']} | Lost: {stats['lost']} ({loss_pct:.1f}%)"
                if stats['received'] > 0:
                    stats_text += f" | Min/Avg/Max: {min_time:.0f}/{avg_time:.1f}/{stats['max_time']:.0f}ms"
                
                stats_label.config(text=stats_text)
                result_text.see(tk.END)
                
                time.sleep(interval)
                
            except Exception as e:
                result_text.insert(tk.END, f"[{datetime.now().strftime('%H:%M:%S')}] Error: {str(e)}\n")
                time.sleep(interval)
    
    def start_monitor():
        if not host_entry.get().strip():
            messagebox.showwarning("Input Error", "Please enter a host to monitor.")
            return
            
        if monitor_state['running']:
            return
            
        monitor_state['running'] = True
        monitor_state['thread'] = threading.Thread(target=ping_monitor, daemon=True)
        monitor_state['thread'].start()
        
        start_btn.config(state='disabled')
        stop_btn.config(state='normal')
        status_label.config(text="Status: Running", foreground='#27ae60')
        
        # Reset stats
        stats.update({'sent': 0, 'received': 0, 'lost': 0, 'min_time': float('inf'), 'max_time': 0, 'total_time': 0})
    
    def stop_monitor():
        monitor_state['running'] = False
        start_btn.config(state='normal')
        stop_btn.config(state='disabled')
        status_label.config(text="Status: Stopped", foreground='#e74c3c')
    
    def clear_results():
        result_text.delete(1.0, tk.END)
        stats.update({'sent': 0, 'received': 0, 'lost': 0, 'min_time': float('inf'), 'max_time': 0, 'total_time': 0})
        stats_label.config(text="")
    
    # Control buttons
    button_frame = ttk.Frame(control_frame)
    button_frame.pack(fill='x', pady=(8,0))
    
    start_btn = ttk.Button(button_frame, text="🟢 Start Monitor", command=start_monitor)
    start_btn.pack(side='left', padx=(0,5))
    
    stop_btn = ttk.Button(button_frame, text="🔴 Stop Monitor", command=stop_monitor, state='disabled')
    stop_btn.pack(side='left', padx=(0,5))
    
    clear_btn = ttk.Button(button_frame, text="🗑️ Clear", command=clear_results)
    clear_btn.pack(side='left')

def create_port_scanner_tab(tab):
    import socket
    from datetime import datetime
    
    # Scanner state
    scanner_state = {'running': False}
    
    # Header
    header_frame = ttk.Frame(tab, padding=(10, 8))
    header_frame.pack(fill='x')
    ttk.Label(header_frame, text="🔍 Port Scanner", font=('Segoe UI', 12, 'bold'), foreground='#2c3e50').pack()
    
    # Controls
    control_frame = ttk.LabelFrame(tab, text=" Scanner Settings ", padding=8)
    control_frame.pack(fill='x', padx=10, pady=(0,8))
    
    input_frame = ttk.Frame(control_frame)
    input_frame.pack(fill='x')
    
    ttk.Label(input_frame, text="Host:").pack(side='left', padx=(0,5))
    host_entry = ttk.Entry(input_frame, width=25)
    host_entry.pack(side='left', padx=(0,10))
    
    ttk.Label(input_frame, text="Ports:").pack(side='left', padx=(0,5))
    ports_entry = ttk.Entry(input_frame, width=20)
    ports_entry.insert(0, "80,443,22,21,25,53,110,993,995")
    ports_entry.pack(side='left', padx=(0,10))
    
    ttk.Label(input_frame, text="Timeout:").pack(side='left', padx=(0,5))
    timeout_var = tk.StringVar(value="3")
    timeout_entry = ttk.Entry(input_frame, textvariable=timeout_var, width=5)
    timeout_entry.pack(side='left')
    
    # Status
    status_frame = ttk.Frame(control_frame)
    status_frame.pack(fill='x', pady=(8,0))
    
    status_label = ttk.Label(status_frame, text="Ready to scan", font=('Segoe UI', 9), foreground='#27ae60')
    status_label.pack(side='left')
    
    progress_bar = ttk.Progressbar(status_frame, length=200, mode="determinate")
    progress_bar.pack(side='right')
    
    # Results
    results_frame = ttk.LabelFrame(tab, text=" Scan Results ", padding=8)
    results_frame.pack(fill='both', expand=True, padx=10, pady=(0,8))
    
    result_text = scrolledtext.ScrolledText(results_frame, width=80, height=15,
                                          font=("Consolas", 9),
                                          bg='#2c3e50', fg='#ecf0f1')
    result_text.pack(fill='both', expand=True)
    
    def scan_port(host, port, timeout):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def get_service_name(port):
        services = {
            21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",
            80: "HTTP", 110: "POP3", 143: "IMAP", 443: "HTTPS", 993: "IMAPS",
            995: "POP3S", 3389: "RDP", 5432: "PostgreSQL", 3306: "MySQL"
        }
        return services.get(port, "Unknown")
    
    def parse_ports(ports_str):
        ports = []
        for part in ports_str.split(','):
            part = part.strip()
            if '-' in part:
                start, end = map(int, part.split('-'))
                ports.extend(range(start, end + 1))
            else:
                ports.append(int(part))
        return ports
    
    def run_port_scan():
        if scanner_state['running']:
            return
            
        host = host_entry.get().strip()
        ports_str = ports_entry.get().strip()
        
        if not host or not ports_str:
            messagebox.showwarning("Input Error", "Please enter host and ports.")
            return
            
        try:
            timeout = float(timeout_var.get())
            ports = parse_ports(ports_str)
        except ValueError:
            messagebox.showerror("Error", "Invalid port format or timeout value.")
            return
            
        scanner_state['running'] = True
        scan_btn.config(state='disabled')
        result_text.delete(1.0, tk.END)
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        result_text.insert(tk.END, f"Port scan started at {timestamp}\n")
        result_text.insert(tk.END, f"Target: {host}\n")
        result_text.insert(tk.END, f"Ports: {len(ports)} total\n")
        result_text.insert(tk.END, f"Timeout: {timeout}s\n\n")
        
        open_ports = []
        closed_ports = []
        
        progress_bar['maximum'] = len(ports)
        progress_bar['value'] = 0
        
        for i, port in enumerate(ports):
            if not scanner_state['running']:
                break
                
            status_label.config(text=f"Scanning port {port}...")
            app.update_idletasks()
            
            if scan_port(host, port, timeout):
                service = get_service_name(port)
                result_text.insert(tk.END, f"Port {port:5d} - OPEN    [{service}]\n")
                result_text.tag_add("open", f"{result_text.index(tk.END)}-2l", f"{result_text.index(tk.END)}-1l")
                result_text.tag_config("open", foreground="#27ae60")
                open_ports.append(port)
            else:
                closed_ports.append(port)
                
            progress_bar['value'] = i + 1
            result_text.see(tk.END)
            
        # Summary
        result_text.insert(tk.END, f"\n--- Scan Summary ---\n")
        result_text.insert(tk.END, f"Open ports: {len(open_ports)}\n")
        result_text.insert(tk.END, f"Closed ports: {len(closed_ports)}\n")
        
        if open_ports:
            result_text.insert(tk.END, f"Open: {', '.join(map(str, open_ports))}\n")
            
        status_label.config(text="Scan completed")
        scanner_state['running'] = False
        scan_btn.config(state='normal')
    
    def stop_scan():
        scanner_state['running'] = False
        scan_btn.config(state='normal')
        status_label.config(text="Scan stopped")
    
    def clear_results():
        result_text.delete(1.0, tk.END)
        progress_bar['value'] = 0
        status_label.config(text="Ready to scan")
    
    # Control buttons
    button_frame = ttk.Frame(control_frame)
    button_frame.pack(fill='x', pady=(8,0))
    
    scan_btn = ttk.Button(button_frame, text="🔍 Start Scan", 
                         command=lambda: threading.Thread(target=run_port_scan, daemon=True).start())
    scan_btn.pack(side='left', padx=(0,5))
    
    stop_btn = ttk.Button(button_frame, text="⏹️ Stop", command=stop_scan)
    stop_btn.pack(side='left', padx=(0,5))
    
    clear_btn = ttk.Button(button_frame, text="🗑️ Clear", command=clear_results)
    clear_btn.pack(side='left')



if __name__ == "__main__":
    app = tk.Tk()
    app.title("Infor NetFlow - Network Diagnostic Tools")
    app.geometry("800x700")
    app.configure(bg='#ecf0f1')
    
    # Set window icon
    try:
        import os
        # Get the correct path for PyInstaller
        if hasattr(sys, '_MEIPASS'):
            icon_path = os.path.join(sys._MEIPASS, 'infor.ico')
        else:
            icon_path = 'infor.ico'
        
        if os.path.exists(icon_path):
            app.iconbitmap(icon_path)
        else:
            print(f"Icon file not found: {icon_path}")
    except Exception as e:
        print(f"Icon loading failed: {e}")
    
    style = ttk.Style()
    style.configure('Main.TNotebook', background='#ecf0f1')
    style.configure('Main.TNotebook.Tab', padding=[10, 5], font=('Segoe UI', 9))
    
    notebook = ttk.Notebook(app, style='Main.TNotebook')
    notebook.pack(expand=True, fill='both', padx=5, pady=5)
    
    network_tools_tab = ttk.Frame(notebook)
    notebook.add(network_tools_tab, text="Network Tools")
    
    ping_monitor_tab = ttk.Frame(notebook)
    notebook.add(ping_monitor_tab, text="Ping Monitor")
    
    port_scanner_tab = ttk.Frame(notebook)
    notebook.add(port_scanner_tab, text="Port Scanner")
    
    create_network_tools_tab(network_tools_tab)
    create_ping_monitor_tab(ping_monitor_tab)
    create_port_scanner_tab(port_scanner_tab)
    
    app.mainloop()

