"""
DICOM Visualizer
医療画像(DICOM)を表示するGUIアプリケーション
"""

import os
import sys
import numpy as np
import pydicom
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk


class DicomVisualizer:
    def __init__(self, root):
        self.root = root
        self.root.title("DICOM Visualizer")
        self.root.geometry("1400x900")
        
        # データ格納用
        self.dicom_files = []
        self.volume_data = None
        self.current_axial_slice = 0
        self.current_sagittal_slice = 0
        self.current_coronal_slice = 0
        self.window_width = 400
        self.window_level = 40
        self.view_mode = "sagittal"  # sagittal or coronal
        
        self.setup_ui()
        
    def setup_ui(self):
        """UIのセットアップ"""
        # メニューバー
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="ファイル", menu=file_menu)
        file_menu.add_command(label="DICOMフォルダを開く", command=self.load_dicom_folder)
        file_menu.add_separator()
        file_menu.add_command(label="終了", command=self.root.quit)
        
        # メインフレーム
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 画像表示エリア
        image_frame = ttk.Frame(main_frame)
        image_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Axial画像
        axial_frame = ttk.LabelFrame(image_frame, text="Axial View", padding="5")
        axial_frame.grid(row=0, column=0, padx=5, pady=5, sticky=(tk.N, tk.S, tk.E, tk.W))
        
        self.axial_canvas = tk.Canvas(axial_frame, width=512, height=512, bg='black')
        self.axial_canvas.pack(expand=True, fill=tk.BOTH)
        
        self.axial_info_label = ttk.Label(axial_frame, text="スライス: - / -")
        self.axial_info_label.pack(pady=(5, 0))
        
        # Sagittal/Coronal画像
        other_frame = ttk.LabelFrame(image_frame, text="Sagittal View", padding="5")
        other_frame.grid(row=0, column=1, padx=5, pady=5, sticky=(tk.N, tk.S, tk.E, tk.W))
        self.other_frame_label = other_frame
        
        self.other_canvas = tk.Canvas(other_frame, width=512, height=512, bg='black')
        self.other_canvas.pack(expand=True, fill=tk.BOTH)
        
        self.other_info_label = ttk.Label(other_frame, text="スライス: - / -")
        self.other_info_label.pack(pady=(5, 0))
        
        # コントロールパネル
        control_frame = ttk.LabelFrame(main_frame, text="コントロール", padding="10")
        control_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # ビューモード選択
        view_mode_frame = ttk.Frame(control_frame)
        view_mode_frame.grid(row=0, column=0, columnspan=2, pady=5)
        
        ttk.Label(view_mode_frame, text="表示モード:").pack(side=tk.LEFT, padx=5)
        self.view_mode_var = tk.StringVar(value="sagittal")
        ttk.Radiobutton(view_mode_frame, text="Sagittal", variable=self.view_mode_var, 
                       value="sagittal", command=self.change_view_mode).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(view_mode_frame, text="Coronal", variable=self.view_mode_var, 
                       value="coronal", command=self.change_view_mode).pack(side=tk.LEFT, padx=5)
        
        # Axialスライス
        ttk.Label(control_frame, text="Axial スライス:").grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.axial_slider = ttk.Scale(control_frame, from_=0, to=100, orient=tk.HORIZONTAL,
                                     command=self.update_axial_slice, length=400)
        self.axial_slider.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5, padx=(0, 5))
        self.axial_slider.set(0)
        
        # Sagittal/Coronalスライス
        self.other_label = ttk.Label(control_frame, text="Sagittal スライス:")
        self.other_label.grid(row=2, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.other_slider = ttk.Scale(control_frame, from_=0, to=100, orient=tk.HORIZONTAL,
                                     command=self.update_other_slice, length=400)
        self.other_slider.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5, padx=(0, 5))
        self.other_slider.set(0)
        
        # Window Width
        ttk.Label(control_frame, text="Window Width:").grid(row=3, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.ww_slider = ttk.Scale(control_frame, from_=1, to=2000, orient=tk.HORIZONTAL,
                                   command=self.update_window_width, length=400)
        self.ww_slider.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=5, padx=(0, 5))
        self.ww_slider.set(400)
        self.ww_value_label = ttk.Label(control_frame, text="400")
        self.ww_value_label.grid(row=3, column=2, sticky=tk.W, padx=(5, 0), pady=5)
        
        # Window Level
        ttk.Label(control_frame, text="Window Level:").grid(row=4, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.wl_slider = ttk.Scale(control_frame, from_=-1000, to=1000, orient=tk.HORIZONTAL,
                                   command=self.update_window_level, length=400)
        self.wl_slider.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5, padx=(0, 5))
        self.wl_slider.set(40)
        self.wl_value_label = ttk.Label(control_frame, text="40")
        self.wl_value_label.grid(row=4, column=2, sticky=tk.W, padx=(5, 0), pady=5)
        
        # 下部の余白を追加
        bottom_spacer = ttk.Frame(main_frame, height=10)
        bottom_spacer.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        # グリッド設定 - 重要: weightを設定してリサイズに対応
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # main_frameのグリッド設定
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)  # 画像エリアが伸縮
        main_frame.rowconfigure(1, weight=0)  # コントロールパネルは固定
        
        # image_frameのグリッド設定
        image_frame.columnconfigure(0, weight=1)
        image_frame.columnconfigure(1, weight=1)
        image_frame.rowconfigure(0, weight=1)
        
        # control_frameのグリッド設定
        control_frame.columnconfigure(1, weight=1)
        
    def load_dicom_folder(self):
        """DICOMファイルを含むフォルダを読み込む"""
        folder_path = filedialog.askdirectory(title="DICOMフォルダを選択")
        if not folder_path:
            return
        
        try:
            # DICOMファイルを検索
            dicom_files = []
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    if file.endswith('.dcm'):
                        dicom_files.append(os.path.join(root, file))
            
            if not dicom_files:
                messagebox.showerror("エラー", "DICOMファイルが見つかりませんでした")
                return
            
            # DICOMファイルを読み込んで位置情報でソート
            dicom_data = []
            for file_path in dicom_files:
                try:
                    ds = pydicom.dcmread(file_path)
                    if hasattr(ds, 'ImagePositionPatient') and hasattr(ds, 'pixel_array'):
                        dicom_data.append((ds.ImagePositionPatient[2], ds, file_path))
                except Exception as e:
                    print(f"読み込みエラー {file_path}: {e}")
            
            if not dicom_data:
                messagebox.showerror("エラー", "有効なDICOM画像が見つかりませんでした")
                return
            
            # Z座標でソート
            dicom_data.sort(key=lambda x: x[0])
            self.dicom_files = [item[1] for item in dicom_data]
            
            # 3Dボリュームデータを作成
            self.create_volume_data()
            
            # スライダーの範囲を設定
            self.axial_slider.configure(to=len(self.dicom_files) - 1)
            self.axial_slider.set(len(self.dicom_files) // 2)
            
            if self.volume_data is not None:
                _, height, width = self.volume_data.shape
                if self.view_mode == "sagittal":
                    self.other_slider.configure(to=width - 1)
                    self.other_slider.set(width // 2)
                else:
                    self.other_slider.configure(to=height - 1)
                    self.other_slider.set(height // 2)
            
            # 画像を表示
            self.update_display()
            
            messagebox.showinfo("成功", f"{len(self.dicom_files)}枚のDICOM画像を読み込みました")
            
        except Exception as e:
            messagebox.showerror("エラー", f"読み込み中にエラーが発生しました:\n{str(e)}")
    
    def create_volume_data(self):
        """3Dボリュームデータを作成"""
        if not self.dicom_files:
            return
        
        # 最初のスライスから形状を取得
        first_slice = self.dicom_files[0].pixel_array
        depth = len(self.dicom_files)
        height, width = first_slice.shape
        
        # 3D配列を作成
        self.volume_data = np.zeros((depth, height, width), dtype=np.float32)
        
        for i, ds in enumerate(self.dicom_files):
            # ピクセルデータを取得してHU値に変換
            pixel_array = ds.pixel_array.astype(np.float32)
            
            # RescaleSlopeとRescaleInterceptを適用
            if hasattr(ds, 'RescaleSlope') and hasattr(ds, 'RescaleIntercept'):
                pixel_array = pixel_array * ds.RescaleSlope + ds.RescaleIntercept
            
            self.volume_data[i] = pixel_array
    
    def apply_window(self, image_array):
        """Window Width/Levelを適用"""
        ww = self.window_width
        wl = self.window_level
        
        # Window処理
        min_value = wl - ww / 2
        max_value = wl + ww / 2
        
        windowed = np.clip(image_array, min_value, max_value)
        windowed = ((windowed - min_value) / (max_value - min_value) * 255).astype(np.uint8)
        
        return windowed
    
    def update_axial_slice(self, value):
        """Axialスライスを更新"""
        self.current_axial_slice = int(float(value))
        self.update_display()
    
    def update_other_slice(self, value):
        """Sagittal/Coronalスライスを更新"""
        if self.view_mode == "sagittal":
            self.current_sagittal_slice = int(float(value))
        else:
            self.current_coronal_slice = int(float(value))
        self.update_display()
    
    def update_window_width(self, value):
        """Window Widthを更新"""
        self.window_width = float(value)
        self.ww_value_label.config(text=f"{int(self.window_width)}")
        self.update_display()
    
    def update_window_level(self, value):
        """Window Levelを更新"""
        self.window_level = float(value)
        self.wl_value_label.config(text=f"{int(self.window_level)}")
        self.update_display()
    
    def change_view_mode(self):
        """表示モードを変更"""
        self.view_mode = self.view_mode_var.get()
        
        if self.view_mode == "sagittal":
            self.other_frame_label.config(text="Sagittal View")
            self.other_label.config(text="Sagittal スライス:")
            if self.volume_data is not None:
                _, _, width = self.volume_data.shape
                self.other_slider.configure(to=width - 1)
                self.other_slider.set(width // 2)
        else:
            self.other_frame_label.config(text="Coronal View")
            self.other_label.config(text="Coronal スライス:")
            if self.volume_data is not None:
                _, height, _ = self.volume_data.shape
                self.other_slider.configure(to=height - 1)
                self.other_slider.set(height // 2)
        
        self.update_display()
    
    def update_display(self):
        """画像表示を更新"""
        if self.volume_data is None:
            return
        
        # Axial画像を取得
        axial_image = self.volume_data[self.current_axial_slice]
        axial_windowed = self.apply_window(axial_image)
        
        # クロスラインを描画
        axial_with_line = self.draw_crossline(axial_windowed)
        
        # Axial画像を表示
        self.display_image(self.axial_canvas, axial_with_line)
        self.axial_info_label.config(
            text=f"スライス: {self.current_axial_slice + 1} / {len(self.dicom_files)}"
        )
        
        # Sagittal/Coronal画像を取得
        if self.view_mode == "sagittal":
            other_image = self.volume_data[:, :, self.current_sagittal_slice]
            other_windowed = self.apply_window(other_image)
            slice_num = self.current_sagittal_slice
            max_slices = self.volume_data.shape[2]
        else:
            other_image = self.volume_data[:, self.current_coronal_slice, :]
            other_windowed = self.apply_window(other_image)
            slice_num = self.current_coronal_slice
            max_slices = self.volume_data.shape[1]
        
        # 画像を表示
        self.display_image(self.other_canvas, other_windowed)
        self.other_info_label.config(
            text=f"スライス: {slice_num + 1} / {max_slices}"
        )
    
    def draw_crossline(self, image_array):
        """Axial画像にクロスラインを描画"""
        # RGBに変換
        image_rgb = np.stack([image_array] * 3, axis=-1)
        
        height, width = image_array.shape
        
        if self.view_mode == "sagittal":
            # Sagittal: 縦線
            x = int(self.current_sagittal_slice * width / self.volume_data.shape[2])
            if 0 <= x < width:
                image_rgb[:, x, :] = [255, 0, 0]  # 赤色
                # 太い線にする
                if x > 0:
                    image_rgb[:, x-1, :] = [255, 0, 0]
                if x < width - 1:
                    image_rgb[:, x+1, :] = [255, 0, 0]
        else:
            # Coronal: 横線
            y = int(self.current_coronal_slice * height / self.volume_data.shape[1])
            if 0 <= y < height:
                image_rgb[y, :, :] = [255, 0, 0]  # 赤色
                # 太い線にする
                if y > 0:
                    image_rgb[y-1, :, :] = [255, 0, 0]
                if y < height - 1:
                    image_rgb[y+1, :, :] = [255, 0, 0]
        
        return image_rgb
    
    def display_image(self, canvas, image_array):
        """Canvasに画像を表示"""
        # 画像をリサイズ
        if len(image_array.shape) == 3:
            # RGB画像
            pil_image = Image.fromarray(image_array.astype(np.uint8))
        else:
            # グレースケール画像
            pil_image = Image.fromarray(image_array)
        
        # キャンバスサイズに合わせてリサイズ
        canvas_width = canvas.winfo_width() if canvas.winfo_width() > 1 else 512
        canvas_height = canvas.winfo_height() if canvas.winfo_height() > 1 else 512
        
        pil_image = pil_image.resize((canvas_width, canvas_height), Image.Resampling.LANCZOS)
        
        # PhotoImageに変換
        photo = ImageTk.PhotoImage(pil_image)
        
        # Canvasに表示
        canvas.delete("all")
        canvas.create_image(canvas_width // 2, canvas_height // 2, image=photo)
        canvas.image = photo  # 参照を保持


def main():
    root = tk.Tk()
    app = DicomVisualizer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
