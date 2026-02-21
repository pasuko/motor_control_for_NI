import nidaqmx
from nidaqmx.constants import AcquisitionType, Edge

# デバイス設定
dev_name = 'Dev4'
target_pulse_freq = 100000.0  # 出力したいパルス周波数 (10kHz)
pulse_count = 1000000           # 出力するパルス数

with nidaqmx.Task() as task:
    # チャンネル追加
    task.do_channels.add_do_chan(
        f'{dev_name}/port0/line0:5',
        line_grouping=nidaqmx.constants.LineGrouping.CHAN_FOR_ALL_LINES
    )

    # 波形データの生成 ([n, 0, n, 0, ...])
    # 10kHzを出すためのビットパターン（例：n=3）
    n = 1 
    data = [n, 0] * pulse_count

    # ハードウェアタイミングの設定
    # パルス周波数の2倍のサンプルレートを指定
    task.timing.cfg_samp_clk_timing(
        rate=target_pulse_freq * 2,
        active_edge=Edge.RISING,
        sample_mode=AcquisitionType.FINITE,
        samps_per_chan=len(data)
    )

    # データ書き込み
    task.write(data, auto_start=False)

    # 出力開始（ここからDAQ内部クロックで10kHzが正確に刻まれます）
    task.start()
    
    # 完了まで待機
    task.wait_until_done(timeout=600.0)
    task.stop()