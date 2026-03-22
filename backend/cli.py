import os
import sys
import argparse
import time
from uuid import uuid4

# Add the backend directory to the Python path so we can import app modules directly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.video_processor import VideoProcessor

def print_progress(progress: int, stage: str):
    """
    Console progress bar callback for the VideoProcessor.
    """
    bar_length = 40
    filled_len = int(bar_length * progress // 100)
    bar = '=' * filled_len + '-' * (bar_length - filled_len)
    
    # Format stage name to be more readable
    stage_display = stage.replace('_', ' ').title()
    if stage == "completed":
         # Clear the line and print final message
         sys.stdout.write(f'\r\033[K✓ Processing Complete! [100%]\n')
    else:
         sys.stdout.write(f'\r[{bar}] {progress}% - {stage_display}...')
    sys.stdout.flush()

def main():
    parser = argparse.ArgumentParser(description="ReFrame CLI - Auto-Frame 16:9 Video to 9:16 Vertical")
    parser.add_argument("input", help="Path to the input video file")
    parser.add_argument("-o", "--output", help="Path to save the processed output video (optional). Defaults to <input_name>_vertical.mp4")
    parser.add_argument("-c", "--crop-data", help="Path to save the tracking/crop data JSON (optional)")
    
    args = parser.parse_args()
    
    input_path = os.path.abspath(args.input)
    
    if not os.path.exists(input_path):
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)
        
    # Determine output path
    if args.output:
        output_path = os.path.abspath(args.output)
    else:
        # Default: append _vertical to the original filename
        base_name, ext = os.path.splitext(input_path)
        output_path = f"{base_name}_vertical{ext}"
        
    print(f"\n--- ReFrame CLI ---")
    print(f"Input:  {input_path}")
    print(f"Output: {output_path}")
    print("-" * 19 + "\n")
    
    start_time = time.time()
    
    # We use a dummy UUID since there is no DB record for CLI runs
    job_id = uuid4()
    
    # Initialize processor
    try:
        processor = VideoProcessor(
            job_id=job_id,
            video_path=input_path,
            output_path=output_path,
            progress_callback=print_progress
        )
        
        # 1. Detect subjects
        processor.detect_frames()
        
        # 2. Track & Smooth
        processor.track_and_smooth()
        
        # 3. Interpolate frames for 60fps/30fps fluid motion
        processor.crop_data = processor.interpolate_crop_data()
        
        # 4. Process and render final video
        success = processor.process_video_dynamic()
        
        if success:
            end_time = time.time()
            elapsed_time = end_time - start_time
            print(f"\nSuccess! Video saved to: {output_path}")
            print(f"Total processing time: {elapsed_time:.2f} seconds.")
            
            # Save crop data if requested
            if args.crop_data:
                crop_data_path = os.path.abspath(args.crop_data)
                processor.save_crop_data(crop_data_path)
                print(f"Crop data saved to: {crop_data_path}")
        else:
            print("\n\nError: Video processing failed during the rendering stage.")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n\nAn error occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
