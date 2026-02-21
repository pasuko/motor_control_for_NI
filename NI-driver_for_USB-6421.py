#--------10--------20--------30--------40--------50--------60--------70-------#
import threading
import time
import nidaqmx
from nidaqmx.system import System
from nidaqmx.constants import (LineGrouping)
from nidaqmx.constants import AcquisitionType, Edge
import tkinter as tk
from tkinter import *
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class Main:
    def __init__(self):
        # tkの親ウィンドウ生成
        root = tk.Tk()
        # ウィンドウサイズ設定
        root.geometry("1200x800")

        # dev選択
        NI_Dev = 'Dev1'  # USB-6001
        NI_Dev = 'Dev2'  # USB-6002
        NI_Dev = 'Dev4'  # USB-6421
        self.dev_name = NI_Dev

        # frame作成
        frm_display = tk.Frame(root, width=400, height=800, 
                               bd=2, relief=tk.RIDGE)
        frm_display.place(x=0, y=0)
        frm_moters = tk.Frame(root, width=400, height=800, 
                              bd=2, relief=tk.RIDGE)
        frm_moters.place(x=400, y=0)
        frm_shutter = tk.Frame(root, width=400, height=400, 
                               bd=2, relief=tk.RIDGE)
        frm_shutter.place(x=800, y=0)
        frm_automation = tk.Frame(root, width=400, height=400, 
                                  bd=2, relief=tk.RIDGE)
        frm_automation.place(x=800, y=400)

        # class作成 frame渡し
        self.display = Display(frm_display)
        self.moters = Moters(frm_moters, self.dev_name, self.display)
        self.shutter = Shutter(frm_shutter, self.dev_name, self.display)
        self.automation = Automation(frm_automation, self.moters, 
                                     self.shutter, self.display)
        
        # tkのメインループ開始
        root.mainloop()




class Display:
    def __init__(self, frame):
        self.frm = frame

        # インスタンス変数
        self.displacement = [0.000, 0.000]  # [x, y][mm]
        self.center = [0.000, 0.000]  # [x, y][mm]
        self.angle = 0  # [deg]
        self.range = 1  # [mm]
        self.step = [1000, 1000]  # step/mm for x and y
        self.marked = []  # [[x1, y1], [x2, y2], ...]

        # GUIオブジェクト作成
        self.create_objects()

    

    def create_objects(self):
        frm = self.frm
        
        # 見出し
        lab_display = tk.Label(frm, text='Current Status', 
                            font=("TkDefaultFont", 30, "bold"))
        lab_display.place(x=5, y=0)


        # ----- label生成 -----
        x_posi = [20, 140, 260]
        y_posi = [60 + 40 * i for i in range(6)]

        # labels
        text = [['x', 'y', 'rotations', 'angle'], 
                ['[mm]', '[mm]', '[rot]','[deg]']]

        # label配置
        for i in range(len(text)):
            for j in range(len(text[i])):
                lab = tk.Label(frm, text=text[i][j], 
                            font=("TkDefaultFont", 20, "bold"))
                k = 0
                if i > 0:
                    k += 1
                l = 0
                if j > 1:
                    l += 2
                lab.place(x=x_posi[i + k], y=y_posi[j + l])


        # ----- 可変label -----
        # x
        self.lab_x = tk.Label(frm, text="0.000", width=5, anchor="e", 
                            font=("TkDefaultFont", 20, "bold"))
        self.lab_x.place(x=x_posi[1], y=y_posi[0])
        
        # y
        self.lab_y = tk.Label(frm, text="0.000", width=5, anchor="e", 
                            font=("TkDefaultFont", 20, "bold"))
        self.lab_y.place(x=x_posi[1], y=y_posi[1])
        
        # rot
        self.lab_rot = tk.Label(frm, text="0", width=5, anchor="e", 
                            font=("TkDefaultFont", 20, "bold"))
        self.lab_rot.place(x=x_posi[1], y=y_posi[4])
        
        # angle
        self.lab_angle = tk.Label(frm, text="0", width=5, anchor="e", 
                            font=("TkDefaultFont", 20, "bold"))
        self.lab_angle.place(x=x_posi[1], y=y_posi[5])

        # rot, angler reset button 
        btn_reset = tk.Button(frm, text="Reset", 
                              font=("TkDefaultFont", 20, "bold"), 
                              command = lambda: self.reset_angle())
        btn_reset.place(x = x_posi[1] + 10, y = y_posi[3] - 20)


        # ----- figure生成 -----
        # frame生成
        frm_fig = tk.Frame(frm, width=400, height=400, bd=2, relief=tk.RIDGE)
        frm_fig.place(x=0, y=350)
        frm_fig.grid_propagate(False)   # frameサイズ固定
        frm_fig.grid_rowconfigure(0, weight=1)  # figureを縦方向に拡大縮小
        frm_fig.grid_columnconfigure(0, weight=1)  # figureを横方向に拡大縮小

        # matplotlib設定
        plt.rcParams['font.size'] = 14
        plt.rcParams['font.weight'] = 'bold'
        plt.rcParams['axes.labelweight'] = 'bold'

        # figure生成
        self.fig, self.ax = plt.subplots()
        self.fig.tight_layout() # 余白少ないレイアウト

        # figureをcanvasとしてframeに埋め込む
        canvas = FigureCanvasTkAgg(self.fig, master=frm_fig)
        canvas.draw()
        canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

        # 初期プロット
        self.update_plot()
    


    def update_plot(self):
        # 既存figureを削除
        self.ax.clear()

        # 軸範囲固定
        self.ax.set_xlim( -6.0, 6.0 )
        self.ax.set_ylim( -6.0, 6.0 )
        
        # gridの間隔を1ずつに設定
        self.ax.set_xticks(range(-6, 7, 2))
        self.ax.set_yticks(range(-6, 7, 2))
        self.ax.grid(True)
        
        # ablation rangeの表示
        left = self.center[0] - self.range / 2
        bottom = self.center[1] - self.range / 2
        rect = patches.Rectangle(
            (left, bottom), self.range, self.range, 
            linewidth=2, edgecolor='green', facecolor='none'
        )
        self.ax.add_patch(rect)
        
        # 現在位置の表示
        self.ax.scatter(self.displacement[0], self.displacement[1], 
                        color='blue', s=20)
        
        # marked positionの表示
        if self.marked != []:
            x_data = [pos[0] for pos in self.marked]
            y_data = [pos[1] for pos in self.marked]
            self.ax.scatter(x_data, y_data, color='red', s=2)

        # 描画更新
        self.fig.canvas.draw_idle()



    def update_xy(self, dx, dy):
        # インスタンス変数更新
        self.displacement[0] += dx
        self.displacement[1] += dy
        
        # label更新
        self.lab_x.config(text=f"{self.displacement[0]:.3f}")
        self.lab_y.config(text=f"{self.displacement[1]:.3f}")
        
        # plot更新
        self.update_plot()



    def update_angle(self, d_angle):
        # インスタンス変数更新
        self.angle += d_angle

        # label更新
        self.lab_rot.config(text = f"{int(self.angle // 360)}")
        self.lab_angle.config(text = f"{int(self.angle % 360)}")



    def reset_angle(self):
        # インスタンス変数更新
        self.angle = 0

        # label更新
        self.lab_rot.config(text = f"{int(self.angle // 360)}")
        self.lab_angle.config(text = f"{int(self.angle % 360)}")



    def update_marked(self):
        # インスタンス変数更新
        self.marked.append([self.displacement[0], self.displacement[1]])

        # plot更新
        self.update_plot()



    def update_center(self):
        # インスタンス変数更新
        self.center = [self.displacement[0], self.displacement[1]]

        # plot更新
        self.update_plot()

    

    def update_range(self, new_range):
        # インスタンス変数更新
        self.range = new_range

        # plot更新
        self.update_plot()




class Moters:
    def __init__(self, frame, dev_name, display):
        self.frm = frame
        self.dev_name = dev_name
        """
        self.task = nidaqmx.Task()
        self.task.do_channels.add_do_chan(
        
            dev_name + '/port0/line0:5',    # 0 ~ 5 までの6本のデジタル出力 
            line_grouping=LineGrouping.CHAN_FOR_ALL_LINES)
        self.task.start()   # タスク開始
        CHA(pin 0,1): x
        CHB(pin 2,3): y
        CHC(pin 4,5): rot
        """

        # display classの参照を保持
        self.display = display

        # インスタンス変数
        self.freq_moter = 100000.0    # [Hz] パルス周波数
        self.freq_rot = 500.0    # [Hz] 回転用パルス周波数

        self.step_per_mm = [8640, 8640]    #[x, y] 8640[steps] : 1[mm]
        self.step_per_rot = 1000    # 1000[steps] : 1[rot]
        self.reverse_x = tk.BooleanVar(value=False)
        self.reverse_y = tk.BooleanVar(value=False)
        self.reverse_rot = tk.BooleanVar(value=False)

        # GUIオブジェクト作成
        self.create_objects()

    

    def create_objects(self):
        frm = self.frm

        # ----- Lens ----------------------------------------------------------

        # 見出し
        lab_lens = tk.Label(frm, text='Lens', 
                            font=("TkDefaultFont", 30, "bold"))
        lab_lens.place(x=5, y=0)

        # moving表示
        self.lab_moving = tk.Label(frm, text='',
                            font=("TkDefaultFont", 30, "bold"), fg="red")
        self.lab_moving.place(x=200, y=0)

        # ----- reverse checkbutton -----
        # x軸反転
        chk_reverse_x = tk.Checkbutton(
            frm, text='Reverse X', font=("TkDefaultFont", 12, "bold"),
            variable=self.reverse_x)
        chk_reverse_x.place(x=5, y=45)

        # y軸反転
        chk_reverse_y = tk.Checkbutton(
            frm, text='Reverse Y', font=("TkDefaultFont", 12, "bold"),
            variable=self.reverse_y)
        chk_reverse_y.place(x=5, y=65)
    

        # ----- label 生成 -----
        # 配置用座標
        posi_x = [0 + 45 * i for i in range(9)]
        posi_y = [60 + 35 * i for i in range(9)]

        # 配置するlabel
        text = ["x-", "x+", "y+", "y-"]
        
        # label配置
        for i in range(len(text)):
            lab = tk.Label(frm, text=text[i], 
                            font=("TkDefaultFont", 16, "bold"))
            if i == 0:
                lab.place(x = posi_x[0] + 5, y = posi_y[4])
            elif i == 1:
                lab.place(x = posi_x[-1] + 5, y = posi_y[4])
            elif i == 2:
                lab.place(x = posi_x[4] + 5, y = posi_y[0])
            else:
                lab.place(x = posi_x[4] + 5, y = posi_y[-1])
        

        # -----  button 生成 -----
        # buttonサイズの共通化
        width_btn = 3

        # --- X  ---
        # button textと移動距離のリスト
        text = ["-1", "-0.1", "-0.01", "+0.01", "+0.1", "+1"]
        distance = [[-1, 0], [-0.1, 0], [-0.01, 0], [0.01, 0], [0.1, 0], [1, 0]]
        
        # button配置
        for i in range(len(text)):
            btn = tk.Button(
                frm, text=text[i], font=("TkDefaultFont", 12, "bold"), 
                width=width_btn, command=lambda dx=distance[i][0], 
                dy=distance[i][1] :self.move_lens(dx, dy)
                )
            if i >= 3:
                i += 1
            btn.place(x=posi_x[i + 1], y=posi_y[4])
        
        # --- Y  ---
        # button textと移動距離のリスト
        text = ["+1", "+0.1", "+0.01", "-0.01", "-0.1", "-1"]
        distance = [[0, 1], [0, 0.1], [0, 0.01], [0, -0.01], [0, -0.1], [0, -1]]
        
        # button配置
        for i in range(len(text)):
            btn = tk.Button(
                frm, text=text[i], font=("TkDefaultFont", 12, "bold"), 
                width=width_btn, command=lambda dx=distance[i][0], 
                dy=distance[i][1] :self.move_lens(dx, dy)
                )
            if i >= 3:
                i += 1
            btn.place(x=posi_x[4], y=posi_y[i + 1])


        # --- XY ---
        # button textと移動距離のリスト
        text = ["-1,+1", "+1,+1", "-1,-1", "+1,-1"]
        distance = [[-1, 1], [1, 1], [-1, -1], [1, -1]]

        # button配置
        for i in range(len(text)):
            btn = tk.Button(
                frm, text=text[i], font=("TkDefaultFont", 12, "bold"), 
                width = width_btn + 1, command=lambda dx=distance[i][0], 
                dy=distance[i][1] :self.move_lens(dx, dy)
                )
            if i == 0:
                btn.place(x=posi_x[1] - 5, y=posi_y[1]) 
            elif i == 1:
                btn.place(x=posi_x[-2] - 5, y=posi_y[1])
            elif i == 2:
                btn.place(x=posi_x[1] - 5, y=posi_y[-2])
            else:
                btn.place(x=posi_x[-2] - 5, y=posi_y[-2])


        # --- small XY ---
        # button textと移動距離のリスト
        text = ["-0.1,+0.1", "+0.1,+0.1", "-0.1,-0.1", "+0.1,-0.1"]
        distance = [[-0.1, 0.1], [0.1, 0.1], [-0.1, -0.1], [0.1, -0.1]]
        
        # button配置
        for i in range(len(text)):
            # btn生成
            btn = tk.Button(
                frm, text=text[i], font=("TkDefaultFont", 12, "bold"), 
                width = width_btn + 3, command=lambda dx=distance[i][0], 
                dy=distance[i][1] :self.move_lens(dx, dy)
                )
            # X- Y+
            if i == 0:
                btn.place(x=posi_x[2] - 5, y=posi_y[2]) 
            # X+ Y+
            elif i == 1:
                btn.place(x=posi_x[-3] - 5, y=posi_y[2])
            # X- Y-
            elif i == 2:
                btn.place(x=posi_x[2] - 5, y=posi_y[-3])
            # X+ Y-
            else:
                btn.place(x=posi_x[-3] - 5, y=posi_y[-3])


        # ----- 指定移動距離ボタン -----

        # 配置用座標
        x_posi = [50, 170, 300]
        y_posi = [400, 440, 480]

        # entry生成
        self.ent_dist = tk.Entry(
            frm, width=5, font=("TkDefaultFont", 20, "bold"))
        self.ent_dist.place(x=x_posi[1] - 30, y=y_posi[1] - 7)
        self.ent_dist.insert(0, "0.500")    # 初期値

        # label生成
        lab = tk.Label(frm, text='[mm]', 
                    font=("TkDefaultFont", 20))
        lab.place(x=x_posi[1] + 50, y=y_posi[1] - 7)

        # --- button生成 ---
        # X+
        btn_x_plus = tk.Button(
            frm, text="x +", font=("TkDefaultFont", 16, "bold"), width=5,
            command=lambda: self.move_lens(float(self.ent_dist.get()), 0))
        btn_x_plus.place(x=x_posi[-1], y=y_posi[1] - 10)

        # X-
        btn_x_minus = tk.Button(
            frm, text="x -", font=("TkDefaultFont", 16, "bold"), width=5,
            command=lambda: self.move_lens(-float(self.ent_dist.get()), 0))
        btn_x_minus.place(x=x_posi[0], y=y_posi[1] - 10)
        
        # Y+
        btn_y_plus = tk.Button(
            frm, text="y +", font=("TkDefaultFont", 16, "bold"), width=5,
            command=lambda: self.move_lens(0, float(self.ent_dist.get())))
        btn_y_plus.place(x=x_posi[1], y=y_posi[0] - 10)
        
        # Y-
        btn_y_minus = tk.Button(
            frm, text="y -", font=("TkDefaultFont", 16, "bold"), width=5,
            command=lambda: self.move_lens(0, -float(self.ent_dist.get())))
        btn_y_minus.place(x=x_posi[1], y=y_posi[-1] - 10)
        


        # ----- sample angle --------------------------------------------------

        # 見出し
        lab_angle = tk.Label(frm, text="Angle", 
                             font=("TkDefaultFont", 30, "bold"))
        lab_angle.place(x=5, y=530)

        # rotating表示
        self.lab_rotating = tk.Label(frm, text="", 
                                     font=("TkDefaultFont", 30, "bold"), 
                                     fg="red")
        self.lab_rotating.place(x=180, y=530)
        
        # reverse checkbutton
        chk_reverse_rot = tk.Checkbutton(
            frm, text='Reverse rotation direction', 
            font=("TkDefaultFont", 12, "bold"),
            variable=self.reverse_rot)
        chk_reverse_rot.place(x=5, y=575)


        # ----- rot button ------
        # button配置用座標
        posi_x = [25 + 50 * i for i in range(7)]
        
        # 回転角度リスト
        angles = [[360, 180, 90, 45, 15, 5, 1], 
                  [-360, -180, -90, -45, -15, -5, -1]]

        # button配置
        for i in range(len(angles)):
            for j in range(len(angles[i])):
                btn = tk.Button(
                    frm, text=f"{angles[i][j]}", 
                    font=("TkDefaultFont", 12, "bold"), 
                    width=4, 
                    command=lambda d_angle = angles[i][j]: 
                    self.rotate_sample(d_angle)
                    )
                btn.place(x=posi_x[j], y= 610 + i * 40)

    
    def move_lens(self, dist_x, dist_y):

        def thre_move_lens():
            # moving表示
            self.lab_moving.config(text="Moving...")
            self.lab_moving.update_idletasks()  # 表示更新

            # 移動ステップ数計算
            step_x = int(dist_x * self.step_per_mm[0])
            step_y = int(dist_y * self.step_per_mm[1])
            
            # 斜めと直線の移動に分ける
            step_1 = min(abs(step_x), abs(step_y))
            step_2 = max(abs(step_x), abs(step_y)) - step_1

            # ----- task用の出力インデックス計算 -----
            """
            X+ : 2**0 = 1
            X- : 2**1 = 2
            Y+ : 2**2 = 4
            Y- : 2**3 = 8
            """
            # --- x, y の正負を確認 ---
            # x +
            if step_x > 0:
                if self.reverse_x.get():
                    n_x = 2
                else:
                    n_x = 1
            # x -
            elif step_x < 0:
                if self.reverse_x.get():
                    n_x = 1
                else:
                    n_x = 2
            # x == 0
            else:
                n_x = 0
            
            # y +
            if step_y > 0:
                if self.reverse_y.get():
                    n_y = 8
                else:
                    n_y = 4
            # y -
            elif step_y < 0:
                if self.reverse_y.get():
                    n_y = 4
                else:
                    n_y = 8
            # y == 0
            else:
                n_y = 0


            # --- decide n for step_1 and step_2 ---
            """
            # step_1: 斜め移動 (xyは同じステップ数移動)
            # step_2: 直線移動 (step1で終了した場合 n = 0)
            """
            # decide n_1 for step_1
            n_1 = n_x + n_y

            # decide n_2 for step_2
            n_2 = 0

            if abs(step_x) < abs(step_y):
                n_2 = n_y
            elif abs(step_x) > abs(step_y):
                n_2 = n_x


            # ----- task -----
            list_task = []
            
            # step_1
            if n_1 != 0:
                for _ in range(step_1):
                    list_task.extend([n_1, 0])
            
            # step_2
            if n_2 != 0:
                for _ in range(step_2):
                    list_task.extend([n_2, 0])

            with nidaqmx.Task() as task:
                task.do_channels.add_do_chan(
                    f"{self.dev_name}/port0/line0:5",
                    line_grouping=nidaqmx.constants.LineGrouping.CHAN_FOR_ALL_LINES
                )

                # タイミング設定
                task.timing.cfg_samp_clk_timing(
                    rate=self.freq_moter * 2,
                    active_edge=nidaqmx.constants.Edge.RISING,
                    sample_mode=nidaqmx.constants.AcquisitionType.FINITE,
                    samps_per_chan=len(list_task)
                )

                # データ書き込みと実行
                task.write(list_task, auto_start=False)
                task.start()
                
                # 完了待機と停止
                task.wait_until_done(timeout=600.0)
                task.stop()

            # display更新
            self.display.update_xy(dist_x, dist_y)

            # moving表示クリア
            self.lab_moving.config(text="")
        
        # threadで実行
        th = threading.Thread(target=thre_move_lens)
        th.start()
        return th
    

    def rotate_sample(self, angle):
        def thre_rotate_sample():
            # 表示更新
            self.lab_rotating.config(text="Rotating...")
            self.lab_rotating.update_idletasks()

            # ステップ数と方向の計算
            step = int(abs(angle * self.step_per_rot // 360))
            if angle > 0:
                n = 32 if self.reverse_rot.get() else 16
            elif angle < 0:
                n = 16 if self.reverse_rot.get() else 32
            else:
                self.lab_rotating.config(text="")
                return

            # パルス列（リスト）を一気に作成
            # [n, 0, n, 0, ...] というリストを作ることで高速化
            list_task = []
            for _ in range(step):
                list_task.extend([n, 0])

            # NI-DAQmx 制御 (ハードウェアタイミングを使用)
            with nidaqmx.Task() as task:
                task.do_channels.add_do_chan(
                    f"{self.dev_name}/port0/line0:5",
                    line_grouping=nidaqmx.constants.LineGrouping.CHAN_FOR_ALL_LINES
                )

                # ハードウェアクロックを設定
                # self.freq はステップ周波数なので、ON/OFF合わせると2倍のレート
                task.timing.cfg_samp_clk_timing(
                    rate=self.freq_rot * 2,
                    active_edge=nidaqmx.constants.Edge.RISING,
                    sample_mode=nidaqmx.constants.AcquisitionType.FINITE,
                    samps_per_chan=len(list_task)
                )

                # 高速書き込み開始
                task.write(list_task, auto_start=False)
                task.start()
                
                # 完了待機（Pythonはここで待つが、出力自体はNIが高速で行う）
                task.wait_until_done(timeout=600.0)
                task.stop()

            # 回転後の角度を一括更新
            self.display.update_angle(angle)
            self.lab_rotating.config(text="")

        # スレッド実行
        th = threading.Thread(target=thre_rotate_sample, daemon=True)
        th.start()
        return th



class Shutter:
    def __init__(self, frame, dev_name, display):
        self.frm = frame
        self.dev_name = dev_name

        # display classの参照を保持
        self.display = display

        # インスタンス変数
        self.bias = 5.0    # [V] シャッタを開くための電圧
        self.open = False

        # GUIオブジェクト作成
        self.create_objects()
    


    def create_objects(self):
        frm = self.frm
        
        # 見出し
        lab_shutter = tk.Label(frm, text='Shutter', 
                            font=("TkDefaultFont", 30, "bold"))
        lab_shutter.place(x=5, y=0)

        # Single button
        self.btn_single=tk.Button(
            frm, text='Single', 
            font=("TkDefaultFont", 50, "bold"), width=8,
            command = self.single_pulse
            )
        self.btn_single.place(x=30, y=60)

        # Open / Close button
        self.btn_open=tk.Button(
            frm, text="Open", 
            font=("TkDefaultFont", 50, "bold"), width=8,
            command = self.shutter_open
            )
        self.btn_open.place(x=30, y=240)



    def single_pulse(self):
        # 0.1秒間だけバイアス電圧を出力する
        def single_thre():
            self.btn_open["state"] = 'disable'
            
            # 実行のたびにTaskを生成
            with nidaqmx.Task() as task:
                task.ao_channels.add_ao_voltage_chan(f"{self.dev_name}/ao1")
                
                # Open (bias電圧)
                task.write(self.bias)
                time.sleep(0.1)
                # Close (0V)
                task.write(0)

            self.btn_open["state"] = 'normal'
            self.display.update_marked()

        # GUIのフリーズを防ぐためスレッドで実行
        threading.Thread(target=single_thre, daemon=True).start()
    

    
    def shutter_open(self):
        # シャッタの開閉を切り替える
        def shutter_thre():
            # 新規タスク作成
            with nidaqmx.Task() as task:
                task.ao_channels.add_ao_voltage_chan(f"{self.dev_name}/ao1")

                # Close -> Open
                if not self.open:
                    task.write(self.bias)
                    self.display.update_marked()

                    # GUI更新
                    self.btn_open.config(text='Close', bg='red')
                    self.btn_single["state"] = 'disable'
                    self.open = True
                
                # Open -> Close
                else:
                    task.write(0)

                    # GUI更新
                    self.btn_open.config(text='Open', bg='SystemButtonFace')
                    self.btn_single["state"] = 'normal'
                    self.open = False

        threading.Thread(target=shutter_thre, daemon=True).start()




class Automation:
    def __init__(self, frame, class_moters, class_shutter, display):
        
        self.frm = frame

        # classの参照を保持
        self.moters = class_moters
        self.shutter = class_shutter
        self.display = display

        # インスタンス変数
        self.center = [0.0, 0.0]  # [x, y][mm]
        self.range = tk.IntVar(value = 1)  # range of motion (1 x 1 [mm])
        self.num_of_ablation = tk.IntVar(value = 4)  # total num abl points(2x2times)
        self.add_rot = tk.BooleanVar(value = False)

        # GUIオブジェクト作成
        self.create_objects()



    def create_objects(self):
        frm = self.frm

        # 見出し
        lab_automation = tk.Label(frm, text='Automation', 
                            font=("TkDefaultFont", 30, "bold"))
        lab_automation.place(x=5, y=0)

        # ----- set center -----
        # 配置用座標
        posi_x = [10, 130, 210, 310]
        posi_y = [60, 100]
        
        # --- label ---
        text = [['Center x', 'Center y'], ['[mm]', '[mm]']]
        
        for i in range(len(text)):
            for j in range(len(text[i])):
                lab = tk.Label(frm, text=text[i][j], 
                            font=("TkDefaultFont", 20))
                k = 0
                if i > 0:
                    k += 1
                lab.place(x=posi_x[i + k], y=posi_y[j])

        # --- 可変label ---
        self.lab_center_x = tk.Label(frm, text=f"{self.center[0]:.3f}", 
                            font=("TkDefaultFont", 20, "bold"))
        self.lab_center_x.place(x=posi_x[1], y=posi_y[0])
        
        self.lab_center_y = tk.Label(frm, text=f"{self.center[1]:.3f}", 
                            font=("TkDefaultFont", 20, "bold"))
        self.lab_center_y.place(x=posi_x[1], y=posi_y[1])
        

        # --- set button ---
        btn_set_center = tk.Button(
            frm, text="Set", font=("TkDefaultFont", 20, "bold"), #width=10,
            command=lambda: self.set_center()
            )
        btn_set_center.place(x=posi_x[3], y= (posi_y[0] + posi_y[1]) // 2 - 10)


        # ----- range of motion and num of ablations -----
        posi_x = [5, 190, 280]
        posi_y = [160, 200]

        # --- label ---
        text = [["Range of motion", "Number of ablations"],
                ["[mm x mm]", "[times]"]]
        
        for i in range(len(text)):
            for j in range(len(text[i])):
                lab = tk.Label(frm, text=text[i][j], 
                               font=("TkDefaultFont", 12, "bold"))
                k = 0
                if i > 0:
                    k = 1
                lab.place(x=posi_x[i + k], y=posi_y[j])

        # --- range option menu ---
        # option名と値の辞書
        range_dict = {
            " 1x1 " : 1, " 2x2 " : 2, " 3x3 " : 3, " 4x4 " : 4, " 5x5 " : 5, 
            " 6x6 " : 6, " 7x7 " : 7, " 8x8 " : 8, " 9x9 " : 9, "10x10" : 10
        }
        opt_name = list(range_dict.keys())
        
        # 初期値設定
        self.range.set(range_dict[opt_name[0]])
        # key変数設定
        self.range_str = tk.StringVar(value=opt_name[0])

        # option menu として選択されたときの動作
        def on_select_range(selected_key):
            new_range = range_dict[selected_key]
            self.range.set(new_range)
            self.display.update_range(new_range)

        # option menu生成        
        opt_range = tk.OptionMenu(frm, self.range_str, *opt_name, command = on_select_range)
        opt_range.place(x=posi_x[1], y=posi_y[0])
        

        # --- num of ablation option menu ---
        # option名と値
        opt_num_of_abl = [4, 9, 16, 25, 36, 49, 100, 
                          196, 400, 900, 1600, 4900, 10000]
        
        # 初期値設定
        self.num_of_ablation.set(opt_num_of_abl[0])
        
        # option menu生成
        opt_menu_num_of_abl = tk.OptionMenu(frm, self.num_of_ablation, *opt_num_of_abl)
        opt_menu_num_of_abl.place(x = posi_x[1], y= posi_y[1])


        # ----- checkbutton add rot -----
        chk_add_rot = tk.Checkbutton(
            frm, text='add rot for each ablation', font=("TkDefaultFont", 12, "bold"),
            variable=self.add_rot)
        chk_add_rot.place(x=5, y=260)

        # ----- run button -----
        btn_run = tk.Button(
            frm, text="Run auto ablation", font=("TkDefaultFont", 16, "bold"), #width=10,
            command=lambda: self.run_auto_ablation()
            )
        btn_run.place(x=100, y=300)
    


    def set_center(self):
        # インスタンス変数更新
        self.center[0] = self.display.displacement[0]
        self.center[1] = self.display.displacement[1]

        # label更新
        self.lab_center_x["text"] = f"{self.center[0]:.3f}"
        self.lab_center_y["text"] = f"{self.center[1]:.3f}"
        
        # display更新
        self.display.update_center()



    def run_auto_ablation(self):

        # 左下から初めて下から上へ移動する関数
        def move_in_a_square(count):
            # 一辺あたりのablation数
            sqrt_num_of_abl = int(self.num_of_ablation.get() ** 0.5)

            # 移動距離計算
            delta = self.range.get() / max(1, sqrt_num_of_abl - 1)

            # 初回は左下へ移動
            if count == 0:
                left = self.center[0] - self.range.get() / 2
                bottom = self.center[1] - self.range.get() / 2
                return self.moters.move_lens(left - self.display.displacement[0],
                            bottom - self.display.displacement[1])
            
            # 端まで行ったら上へ移動
            elif count % sqrt_num_of_abl == 0:
                return self.moters.move_lens(0, delta)
            
            # それ以外は左右に移動
            else:
                row = count // sqrt_num_of_abl
                # 偶数行: 右
                if row % 2 == 0:
                    return self.moters.move_lens(delta, 0)
                # 奇数行: 左
                else:
                    return self.moters.move_lens(-delta, 0)


        def thre_auto_ablation():
            
            for i in range(self.num_of_ablation.get()):
                
                # move
                move_th = move_in_a_square(i)
                # wait for move end
                if move_th is not None:
                    move_th.join()
                
                # ablation
                time.sleep(0.1)
                self.shutter.single_pulse()
                
                # チェックボックスがオンなら回転も
                if self.add_rot.get():
                    # アブレーション後1秒待機
                    time.sleep(1)

                    # rotate
                    rot_th = self.moters.rotate_sample(360)
                    # wait for rotate end
                    if rot_th is not None:
                        rot_th.join()

        # threadで実行
        th = threading.Thread(target=thre_auto_ablation, daemon=True)
        th.start()        



if __name__=="__main__":
    # Main class生成
    app = Main()
