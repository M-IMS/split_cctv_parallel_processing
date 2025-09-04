# Set Tesseract path for Windows 
#pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


import os
import subprocess
import cv2
import pytesseract
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import glob
import concurrent.futures
from collections import deque

# Set Tesseract path for Windows 
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


class VideoProcessorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CAM 3 Video Processor")
        self.root.geometry("900x800")
        self.root.resizable(True, True)
        
        # Variables
        self.selected_files = []
        self.processing = False
        self.single_folder = tk.BooleanVar(value=True)  # Default to single folder
        self.combine_videos = tk.BooleanVar(value=False)  # Default to not combine
        self.cleanup_files = tk.BooleanVar(value=True)  # Default to cleanup individual files
        self.max_workers = tk.IntVar(value=2)  # Default to 2 parallel workers
        
        # Configure style
        self.style = ttk.Style()
        self.style.configure("TFrame", background="#f0f0f0")
        self.style.configure("TButton", padding=6, relief="flat", background="#ccc")
        self.style.configure("Title.TLabel", font=("Arial", 16, "bold"), background="#f0f0f0")
        self.style.configure("Subtitle.TLabel", font=("Arial", 12), background="#f0f0f0")
        
        # Create main frame
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        self.main_frame.rowconfigure(7, weight=1)
        
        # Title
        title_label = ttk.Label(self.main_frame, text="CAM 3 Video Processor", style="Title.TLabel")
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Description
        desc_label = ttk.Label(self.main_frame, 
                              text="This tool processes video files to detect scenes with 'CAM 3' watermark\nand saves them to output folder(s) based on your selection.",
                              style="Subtitle.TLabel", justify=tk.CENTER)
        desc_label.grid(row=1, column=0, columnspan=3, pady=(0, 20))
        
        # Options frame
        options_frame = ttk.Frame(self.main_frame)
        options_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        options_frame.columnconfigure(1, weight=1)
        
        # Folder option
        folder_option_label = ttk.Label(options_frame, text="Output Organization:")
        folder_option_label.grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        self.single_folder_btn = ttk.Radiobutton(
            options_frame, 
            text="All CAM3 files in single folder", 
            variable=self.single_folder, 
            value=True,
            command=self.toggle_options
        )
        self.single_folder_btn.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        
        self.separate_folder_btn = ttk.Radiobutton(
            options_frame, 
            text="Separate folder for each video", 
            variable=self.single_folder, 
            value=False,
            command=self.toggle_options
        )
        self.separate_folder_btn.grid(row=0, column=2, sticky=tk.W)
        
        # Combine option
        self.combine_check = ttk.Checkbutton(
            options_frame,
            text="Combine all CAM3 scenes into a single video",
            variable=self.combine_videos,
            command=self.toggle_cleanup_option
        )
        self.combine_check.grid(row=1, column=1, columnspan=2, sticky=tk.W, pady=(10, 0))
        
        # Cleanup option
        self.cleanup_check = ttk.Checkbutton(
            options_frame,
            text="Delete individual CAM3 files after combining",
            variable=self.cleanup_files
        )
        self.cleanup_check.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=(5, 0))
        
        # Parallel processing option
        parallel_frame = ttk.Frame(options_frame)
        parallel_frame.grid(row=3, column=1, columnspan=2, sticky=tk.W, pady=(10, 0))
        
        ttk.Label(parallel_frame, text="Parallel workers:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        self.workers_spinbox = ttk.Spinbox(
            parallel_frame, 
            from_=1, 
            to=os.cpu_count() or 4, 
            textvariable=self.max_workers,
            width=5
        )
        self.workers_spinbox.grid(row=0, column=1, sticky=tk.W)
        
        ttk.Label(parallel_frame, text=f"(Max: {os.cpu_count() or 4})").grid(row=0, column=2, sticky=tk.W, padx=(10, 0))
        
        # Button frame
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Select files button
        self.select_btn = ttk.Button(button_frame, text="Select Video Files", command=self.select_files)
        self.select_btn.grid(row=0, column=0, pady=(0, 10), sticky=tk.W, padx=(0, 10))
        
        # Clear selection button
        self.clear_btn = ttk.Button(button_frame, text="Clear Selection", command=self.clear_selection)
        self.clear_btn.grid(row=0, column=1, pady=(0, 10), sticky=tk.W, padx=(0, 10))
        
        # Process button
        self.process_btn = ttk.Button(button_frame, text="Process Videos", command=self.start_processing)
        self.process_btn.grid(row=0, column=2, pady=(0, 10), sticky=tk.E)
        
        # File list label
        file_list_label = ttk.Label(self.main_frame, text="Selected Files:")
        file_list_label.grid(row=4, column=0, sticky=tk.W, pady=(10, 5))
        
        # File listbox with scrollbar
        list_frame = ttk.Frame(self.main_frame)
        list_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        self.file_listbox = tk.Listbox(list_frame, selectmode=tk.EXTENDED)
        self.file_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_listbox.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.file_listbox.configure(yscrollcommand=scrollbar.set)
        
        # Progress frame
        progress_frame = ttk.Frame(self.main_frame)
        progress_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 5))
        
        progress_frame.columnconfigure(1, weight=1)
        
        # Progress label
        self.progress_label = ttk.Label(progress_frame, text="Ready")
        self.progress_label.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 5))
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress_bar.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        # Log frame
        log_frame = ttk.Frame(self.main_frame)
        log_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # Log text widget
        self.log_text = tk.Text(log_frame, height=10, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        log_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(self.main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Set initial button states
        self.update_button_states()
        self.toggle_options()
        
        # Queue for thread-safe logging
        self.log_queue = deque()
        
    def toggle_options(self):
        """Enable or disable options based on folder selection"""
        if self.single_folder.get():
            self.combine_check.config(state=tk.NORMAL)
            self.toggle_cleanup_option()
        else:
            self.combine_videos.set(False)
            self.cleanup_files.set(False)
            self.combine_check.config(state=tk.DISABLED)
            self.cleanup_check.config(state=tk.DISABLED)
            
    def toggle_cleanup_option(self):
        """Enable or disable the cleanup option based on combine selection"""
        if self.single_folder.get() and self.combine_videos.get():
            self.cleanup_check.config(state=tk.NORMAL)
        else:
            self.cleanup_files.set(False)
            self.cleanup_check.config(state=tk.DISABLED)
        
    def log_message(self, message):
        """Add a message to the log (thread-safe)"""
        self.log_queue.append(message)
        self.process_log_queue()
        
    def process_log_queue(self):
        """Process the log queue from the main thread"""
        while self.log_queue:
            message = self.log_queue.popleft()
            self.log_text.configure(state=tk.NORMAL)
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)
        
    def update_button_states(self):
        """Update the state of buttons based on current selection and processing status"""
        has_files = len(self.selected_files) > 0
        
        self.select_btn.config(state=tk.NORMAL if not self.processing else tk.DISABLED)
        self.clear_btn.config(state=tk.NORMAL if has_files and not self.processing else tk.DISABLED)
        self.process_btn.config(state=tk.NORMAL if has_files and not self.processing else tk.DISABLED)
        self.single_folder_btn.config(state=tk.NORMAL if not self.processing else tk.DISABLED)
        self.separate_folder_btn.config(state=tk.NORMAL if not self.processing else tk.DISABLED)
        self.workers_spinbox.config(state=tk.NORMAL if not self.processing else tk.DISABLED)
        
    def select_files(self):
        """Open a dialog to select multiple video files"""
        filetypes = [
            ("Video files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"),
            ("All files", "*.*")
        ]
        
        filenames = filedialog.askopenfilenames(
            title="Select video files to process",
            filetypes=filetypes
        )
        
        if filenames:
            self.selected_files = list(filenames)
            self.update_file_listbox()
            self.log_message(f"Selected {len(self.selected_files)} file(s)")
            self.status_var.set(f"Selected {len(self.selected_files)} file(s)")
            
        self.update_button_states()
    
    def clear_selection(self):
        """Clear the selected files list"""
        self.selected_files = []
        self.update_file_listbox()
        self.log_message("Cleared file selection")
        self.status_var.set("Ready")
        self.update_button_states()
        
    def update_file_listbox(self):
        """Update the listbox with the selected files"""
        self.file_listbox.delete(0, tk.END)
        for file_path in self.selected_files:
            self.file_listbox.insert(tk.END, os.path.basename(file_path))
            
    def start_processing(self):
        """Start processing the selected videos in a separate thread"""
        if not self.selected_files:
            messagebox.showwarning("No Files", "Please select at least one video file to process.")
            return
            
        # Disable buttons during processing
        self.processing = True
        self.update_button_states()
        
        # Reset progress bar
        self.progress_bar['value'] = 0
        self.progress_bar['maximum'] = len(self.selected_files)
        
        # Start processing in a separate thread
        thread = threading.Thread(target=self.process_videos)
        thread.daemon = True
        thread.start()
        
    def process_videos(self):
        """Process all selected video files using parallel processing"""
        # Create output directory based on selection
        if self.single_folder.get():
            cam3_output_dir = "CAM3"
            if not os.path.exists(cam3_output_dir):
                os.makedirs(cam3_output_dir)
            self.log_message(f"All CAM3 files will be saved to: {cam3_output_dir}")
        else:
            self.log_message("CAM3 files will be saved in separate folders for each video")
            
        total_files = len(self.selected_files)
        processed_count = 0
        total_cam3_count = 0
        all_cam3_files = []  # Store all CAM3 files for potential combining
        
        # Process videos in parallel
        max_workers = min(self.max_workers.get(), len(self.selected_files), os.cpu_count() or 2)
        self.log_message(f"Processing {total_files} videos with {max_workers} parallel workers...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all videos for processing
            future_to_video = {
                executor.submit(self.process_single_video, video_path): video_path 
                for video_path in self.selected_files
            }
            
            # Process results as they complete
            for future in concurrent.futures.as_completed(future_to_video):
                video_path = future_to_video[future]
                try:
                    result = future.result()
                    if result:
                        cam3_count, cam3_files = result
                        total_cam3_count += cam3_count
                        all_cam3_files.extend(cam3_files)
                        self.log_message(f"Completed: {os.path.basename(video_path)} ({cam3_count} CAM3 scenes)")
                    else:
                        self.log_message(f"Failed to process: {os.path.basename(video_path)}")
                except Exception as e:
                    self.log_message(f"Error processing {os.path.basename(video_path)}: {str(e)}")
                
                # Update progress
                processed_count += 1
                self.progress_bar['value'] = processed_count
                self.status_var.set(f"Processed {processed_count}/{total_files} videos")
                self.progress_label.config(text=f"Processed {processed_count}/{total_files} videos")
                self.root.update_idletasks()
        
        # Combine videos if requested
        if self.single_folder.get() and self.combine_videos.get() and total_cam3_count > 0:
            self.log_message("Combining CAM3 videos into a single file...")
            self.status_var.set("Combining CAM3 videos...")
            self.progress_label.config(text="Combining CAM3 videos...")
            
            if self.combine_cam3_videos("CAM3", "combined_cam3.mp4"):
                self.log_message("Successfully combined CAM3 videos into combined_cam3.mp4")
                
                # Delete individual files if requested
                if self.cleanup_files.get():
                    self.log_message("Deleting individual CAM3 files...")
                    deleted_count = self.delete_individual_files("CAM3", all_cam3_files)
                    self.log_message(f"Deleted {deleted_count} individual CAM3 files")
            else:
                self.log_message("Failed to combine CAM3 videos")
        
        # Processing complete
        self.processing = False
        self.status_var.set(f"Processing complete. {processed_count} files processed.")
        self.progress_label.config(text="Processing complete")
        
        # Show completion message
        folder_type = "single folder" if self.single_folder.get() else "separate folders"
        combine_msg = " and combined into a single video" if (self.single_folder.get() and self.combine_videos.get() and total_cam3_count > 0) else ""
        delete_msg = " (individual files deleted)" if (self.single_folder.get() and self.combine_videos.get() and self.cleanup_files.get() and total_cam3_count > 0) else ""
        
        messagebox.showinfo("Processing Complete", 
                           f"Successfully processed {processed_count} video file(s).\n"
                           f"Found {total_cam3_count} CAM3 scenes{combine_msg}{delete_msg}.")
        
        # Re-enable buttons
        self.update_button_states()
    
    def process_single_video(self, video_path):
        """Process a single video file (runs in parallel)"""
        try:
            filename = os.path.basename(video_path)
            self.log_message(f"Processing: {filename}")
            
            # Create scene output directory based on input filename
            base_name = os.path.splitext(filename)[0]
            scene_output_dir = f"scene_output_{base_name}"
            
            # Split video into scenes
            self.split_video(video_path, scene_output_dir)
            
            # Analyze scenes and move CAM 3 footage
            if self.single_folder.get():
                cam3_count, cam3_files = self.analyze_scenes_single_folder(scene_output_dir, "CAM3")
            else:
                cam3_output_dir = f"CAM3_{base_name}"
                if not os.path.exists(cam3_output_dir):
                    os.makedirs(cam3_output_dir)
                cam3_count, cam3_files = self.analyze_scenes_separate_folders(scene_output_dir, cam3_output_dir)
            
            # Clean up scene output directory after processing
            shutil.rmtree(scene_output_dir)
            self.log_message(f"Removed temporary directory: {scene_output_dir}")
            
            return cam3_count, cam3_files
                
        except Exception as e:
            self.log_message(f"Error processing {os.path.basename(video_path)}: {str(e)}")
            return 0, []
    
    def split_video(self, video_path, output_dir):
        """Split video into scenes using scenedetect"""
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        command = [
            "scenedetect",
            "--input", video_path,
            "detect-adaptive",
            "split-video",
            "--output", output_dir
        ]
        
        try:
            result = subprocess.run(command, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            error_msg = f"Error during video splitting: {e.stderr}"
            raise Exception(error_msg)
    
    def analyze_scenes_single_folder(self, scene_dir, cam3_dir):
        """Analyze scenes for CAM 3 watermark and move to single CAM3 folder"""
        cam3_count = 0
        cam3_files = []
        
        # Process each video file in scene output directory
        for filename in os.listdir(scene_dir):
            if filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv")):
                filepath = os.path.join(scene_dir, filename)
                
                if self.has_cam3_watermark(filepath):
                    # Create unique filename to avoid conflicts
                    base_filename = os.path.basename(filename)
                    dest_filename = base_filename
                    counter = 1
                    
                    # If file already exists in CAM3, add a number to make it unique
                    while os.path.exists(os.path.join(cam3_dir, dest_filename)):
                        name, ext = os.path.splitext(base_filename)
                        dest_filename = f"{name}_{counter}{ext}"
                        counter += 1
                    
                    # Move file to CAM3 directory
                    dest_path = os.path.join(cam3_dir, dest_filename)
                    shutil.move(filepath, dest_path)
                    cam3_count += 1
                    cam3_files.append(dest_filename)
        
        return cam3_count, cam3_files
    
    def analyze_scenes_separate_folders(self, scene_dir, cam3_dir):
        """Analyze scenes for CAM 3 watermark and move to separate CAM3 folder for this video"""
        cam3_count = 0
        cam3_files = []
        
        # Process each video file in scene output directory
        for filename in os.listdir(scene_dir):
            if filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv")):
                filepath = os.path.join(scene_dir, filename)
                
                if self.has_cam3_watermark(filepath):
                    # Move file to CAM3 directory
                    dest_path = os.path.join(cam3_dir, filename)
                    shutil.move(filepath, dest_path)
                    cam3_count += 1
                    cam3_files.append(filename)
        
        return cam3_count, cam3_files
    
    def combine_cam3_videos(self, cam3_dir, output_filename):
        """Combine all CAM3 videos into a single video file"""
        # Get all video files in the CAM3 directory (excluding the combined file if it exists)
        video_files = []
        for ext in ["*.mp4", "*.avi", "*.mov", "*.mkv", "*.flv", "*.wmv"]:
            for file in glob.glob(os.path.join(cam3_dir, ext)):
                if not file.endswith(output_filename):
                    video_files.append(file)
        
        if not video_files:
            self.log_message("No video files found to combine")
            return False
        
        # Sort files for consistent ordering
        video_files.sort()
        
        # Create a text file listing all videos for ffmpeg concat
        list_file = os.path.join(cam3_dir, "file_list.txt")
        with open(list_file, "w") as f:
            for video_file in video_files:
                f.write(f"file '{os.path.basename(video_file)}'\n")
        
        # Use ffmpeg to concatenate videos
        output_path = os.path.join(cam3_dir, output_filename)
        cmd = [
            "ffmpeg", "-f", "concat", "-safe", "0", "-i", list_file,
            "-c", "copy", output_path, "-y"
        ]
        
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            
            # Clean up the list file
            os.remove(list_file)
            
            return True
        except subprocess.CalledProcessError as e:
            # Clean up the list file even if there was an error
            if os.path.exists(list_file):
                os.remove(list_file)
            return False
    
    def delete_individual_files(self, cam3_dir, files_to_keep=None):
        """Delete individual CAM3 files after combining"""
        deleted_count = 0
        
        # Get all video files in the CAM3 directory
        for ext in ["*.mp4", "*.avi", "*.mov", "*.mkv", "*.flv", "*.wmv"]:
            for file_path in glob.glob(os.path.join(cam3_dir, ext)):
                # Don't delete the combined file
                if not file_path.endswith("combined_cam3.mp4"):
                    # If we have a list of files to keep, check against it
                    if files_to_keep is None or os.path.basename(file_path) not in files_to_keep:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                        except Exception as e:
                            self.log_message(f"Error deleting {file_path}: {str(e)}")
        
        return deleted_count
    
    def has_cam3_watermark(self, video_path):
        """Check if video has CAM 3 watermark"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return False
        
        # Check multiple frames for watermark
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames == 0:
            cap.release()
            return False
            
        check_frames = [0, total_frames//2, total_frames-1]  # First, middle, last frame
        
        for frame_num in check_frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
            ret, frame = cap.read()
            
            if ret:
                # Crop bottom-left region (adjust coordinates as needed)
                height, width = frame.shape[:2]
                roi = frame[height-300:height, 0:500]  # ROI that worked for you
                
                # Convert to grayscale and threshold
                gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
                _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
                
                # Use Tesseract to extract text
                try:
                    text = pytesseract.image_to_string(thresh, config='--psm 7')
                    if "CAM 3" in text:
                        cap.release()
                        return True
                except:
                    # If OCR fails, continue to next frame
                    continue
        
        cap.release()
        return False

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoProcessorApp(root)
    root.mainloop()