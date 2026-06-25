import os   #use to check if the file exists and to navigate the file system
import subprocess #use to run the ffmpeg command
import json #use to parse the json output of the ffprobe command
import pandas as pd #use to read the excel file
from datetime import datetime #use to get the current date

def get_video_metadata(video_path): #use to get the metadata of the video 
    """
    Uses FFprobe to extract chapters and creation time of the video instantly
    """
    print(f" Reading metadata for {video_path}...")
    cmd : str = (
        f'ffprobe -v error -show_chapters -show_entries format=tags=creation_time '
        f'-of json "{video_path}"'
    )
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return json.loads(result.stdout)


#main automation fuction, it triggers get_video_metadata as well. 
def split_and_name_lectures(video_path, excel_path=None): 
    metadata : dict = get_video_metadata(video_path)
    
    # Extract the date the video was actually recorded by Zoom
    creation_time_str = metadata.get("format", {}).get("tags", {}).get("creation_time", "")
    # Fallback to current time if metadata tag is missing
    video_date = datetime.utcnow().date()
    if creation_time_str:
        video_date = datetime.strptime(creation_time_str.split("T")[0], "%Y-%m-%d").date()
        
    chapters = metadata.get("chapters", [])
    if not chapters:
        print("❌ No chapters found. Ensure this is a direct Zoom cloud download.")
        return

    print(f"📅 Video Recording Date Detected: {video_date}")
    print(f"🔍 Found {len(chapters)} operational shifts in this file.")

    # Group chapters into distinct "Course Blocks" based on long gaps
    lecture_idx = 1
    for ch in chapters:
        start_time = float(ch["start_time"])
        end_time = float(ch["end_time"])
        duration = end_time - start_time
        title = ch.get("tags", {}).get("title", "Lecture")

        # Skip tiny accidental button clicks (less than 20 minutes)
        if duration < 1200:
            continue
            
        # DEFAULT NAMING (If Excel matching isn't active yet)
        course_code = "CS"
        course_name = f"Course_Block_{lecture_idx}"
        
        # EXCEL MATCHING LOGIC (Placeholder for your specific sheet layout)
        if excel_path and os.path.exists(excel_path):
            try:
                df = pd.read_excel(excel_path)
                pass
            except Exception as e:
                print(f"⚠️ Excel look up failed, using default names: {e}")

        output_filename = f"{course_code}_{course_name}_Part{lecture_idx}.mp4"
        print(f"✂️ Slicing {title}: {start_time:.1f}s to {end_time:.1f}s -> Saved as: {output_filename}")

        # Lossless FFmpeg cut command 
        cut_cmd = (
            f'ffmpeg -i "{video_path}" -ss {start_time} -to {end_time} '
            f'-c copy "{output_filename}" -y'
        )
        subprocess.run(cut_cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lecture_idx += 1

if __name__ == "__main__":
    split_and_name_lectures("vid1.mp4")
