"""
Debug script to visually check the reference audio file.
This will plot the waveform and show audio properties.
"""
import os
import sys
import numpy as np
import matplotlib.pyplot as plt

# Path to check
audio_path = r"C:\Users\Anmol\Downloads\tts-chunk-2025-12-15T17-10-36-7.wav"

print("=" * 60)
print("Reference Audio Debug Script")
print("=" * 60)

# 1. Check if file exists
print(f"\n1. Checking file existence...")
print(f"   Path: {audio_path}")
if os.path.exists(audio_path):
    print(f"   ✓ File exists")
    file_size = os.path.getsize(audio_path)
    print(f"   File size: {file_size:,} bytes ({file_size / 1024:.2f} KB)")
    
    # Check if readable
    if os.access(audio_path, os.R_OK):
        print(f"   ✓ File is readable")
    else:
        print(f"   ✗ File is NOT readable (permission issue)")
        sys.exit(1)
else:
    print(f"   ✗ File does NOT exist")
    print(f"\n   Checking directory...")
    dir_path = os.path.dirname(audio_path)
    if os.path.exists(dir_path):
        print(f"   ✓ Directory exists: {dir_path}")
        print(f"   Files in directory:")
        try:
            for file in os.listdir(dir_path):
                file_path = os.path.join(dir_path, file)
                size = os.path.getsize(file_path) if os.path.isfile(file_path) else 0
                print(f"     - {file} ({size:,} bytes)")
        except Exception as e:
            print(f"     Error listing directory: {e}")
    else:
        print(f"   ✗ Directory does NOT exist: {dir_path}")
    sys.exit(1)

# 2. Try to load the audio
print(f"\n2. Loading audio file...")
try:
    import soundfile as sf
    audio_data, sample_rate = sf.read(audio_path)
    print(f"   ✓ Successfully loaded audio")
    print(f"   Sample rate: {sample_rate} Hz")
    print(f"   Audio shape: {audio_data.shape}")
    print(f"   Data type: {audio_data.dtype}")
    
    # Check if mono or stereo
    if len(audio_data.shape) == 1:
        print(f"   Channels: Mono")
        duration = len(audio_data) / sample_rate
    else:
        print(f"   Channels: {audio_data.shape[1]} (Stereo/Multi-channel)")
        duration = len(audio_data) / sample_rate
        # Convert to mono for analysis
        audio_data = np.mean(audio_data, axis=1)
    
    print(f"   Duration: {duration:.2f} seconds")
    print(f"   Number of samples: {len(audio_data):,}")
    
except ImportError:
    print(f"   ✗ soundfile not installed. Trying librosa...")
    try:
        import librosa
        audio_data, sample_rate = librosa.load(audio_path, sr=None)
        print(f"   ✓ Successfully loaded audio with librosa")
        print(f"   Sample rate: {sample_rate} Hz")
        print(f"   Audio shape: {audio_data.shape}")
        print(f"   Duration: {len(audio_data) / sample_rate:.2f} seconds")
    except ImportError:
        print(f"   ✗ Neither soundfile nor librosa is installed")
        print(f"   Please install: pip install soundfile librosa")
        sys.exit(1)
except Exception as e:
    print(f"   ✗ Error loading audio: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 3. Analyze audio properties
print(f"\n3. Analyzing audio properties...")
rms = np.sqrt(np.mean(audio_data**2))
peak = np.max(np.abs(audio_data))
print(f"   RMS (average level): {rms:.6f}")
print(f"   Peak amplitude: {peak:.6f}")
print(f"   Peak dB: {20 * np.log10(peak + 1e-10):.2f} dB")

# Check for DC offset
dc_offset = np.mean(audio_data)
print(f"   DC offset: {dc_offset:.8f}")

# Check for silence
silence_threshold = 0.001
silent_samples = np.sum(np.abs(audio_data) < silence_threshold)
silence_percentage = (silent_samples / len(audio_data)) * 100
print(f"   Silent samples (< {silence_threshold}): {silent_samples:,} ({silence_percentage:.1f}%)")

# 4. Plot the waveform
print(f"\n4. Creating visualization...")
try:
    # Create figure with subplots
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))
    fig.suptitle(f'Reference Audio Analysis: {os.path.basename(audio_path)}', fontsize=14, fontweight='bold')
    
    # Plot 1: Full waveform
    time_axis = np.linspace(0, duration, len(audio_data))
    axes[0].plot(time_axis, audio_data, linewidth=0.5, color='blue', alpha=0.7)
    axes[0].set_title('Full Waveform')
    axes[0].set_xlabel('Time (seconds)')
    axes[0].set_ylabel('Amplitude')
    axes[0].grid(True, alpha=0.3)
    axes[0].axhline(y=0, color='black', linestyle='--', linewidth=0.5)
    
    # Plot 2: First 1 second (zoomed in)
    samples_1sec = min(int(sample_rate), len(audio_data))
    axes[1].plot(time_axis[:samples_1sec], audio_data[:samples_1sec], linewidth=0.8, color='green', alpha=0.8)
    axes[1].set_title('First 1 Second (Zoomed)')
    axes[1].set_xlabel('Time (seconds)')
    axes[1].set_ylabel('Amplitude')
    axes[1].grid(True, alpha=0.3)
    axes[1].axhline(y=0, color='black', linestyle='--', linewidth=0.5)
    
    # Plot 3: Last 1 second (to check for glitches at end)
    samples_1sec = min(int(sample_rate), len(audio_data))
    if len(audio_data) > samples_1sec:
        start_idx = len(audio_data) - samples_1sec
        time_end = np.linspace(duration - (samples_1sec / sample_rate), duration, samples_1sec)
        axes[2].plot(time_end, audio_data[start_idx:], linewidth=0.8, color='red', alpha=0.8)
        axes[2].set_title('Last 1 Second (Check for Glitches)')
        axes[2].set_xlabel('Time (seconds)')
        axes[2].set_ylabel('Amplitude')
        axes[2].grid(True, alpha=0.3)
        axes[2].axhline(y=0, color='black', linestyle='--', linewidth=0.5)
    else:
        axes[2].text(0.5, 0.5, 'Audio too short for end analysis', 
                    ha='center', va='center', transform=axes[2].transAxes)
        axes[2].set_title('Last 1 Second (Audio too short)')
    
    plt.tight_layout()
    
    # Save plot
    plot_path = os.path.join(os.path.dirname(audio_path), "reference_audio_debug.png")
    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
    print(f"   ✓ Plot saved to: {plot_path}")
    
    # Show plot
    print(f"   Opening plot window...")
    plt.show()
    
except ImportError:
    print(f"   ✗ matplotlib not installed")
    print(f"   Install with: pip install matplotlib")
    print(f"   Skipping visualization...")
except Exception as e:
    print(f"   ✗ Error creating plot: {e}")
    import traceback
    traceback.print_exc()

# 5. Check audio format compatibility
print(f"\n5. Checking StyleTTS2 compatibility...")
expected_sample_rate = 24000
if sample_rate != expected_sample_rate:
    print(f"   ⚠ Sample rate mismatch!")
    print(f"   Current: {sample_rate} Hz")
    print(f"   Expected: {expected_sample_rate} Hz")
    print(f"   Note: StyleTTS2 will resample to {expected_sample_rate} Hz")
else:
    print(f"   ✓ Sample rate matches StyleTTS2 requirement ({expected_sample_rate} Hz)")

# Check duration (should be 3-5 seconds for best results)
if duration < 2:
    print(f"   ⚠ Audio is very short ({duration:.2f}s). Recommended: 3-5 seconds")
elif duration > 10:
    print(f"   ⚠ Audio is long ({duration:.2f}s). StyleTTS2 works best with 3-5 seconds")
else:
    print(f"   ✓ Duration is appropriate ({duration:.2f}s)")

# Check audio level
if peak < 0.01:
    print(f"   ⚠ Audio level is very low (peak: {peak:.6f}). May cause issues")
elif peak > 0.95:
    print(f"   ⚠ Audio may be clipping (peak: {peak:.6f}). Consider normalizing")
else:
    print(f"   ✓ Audio level is reasonable (peak: {peak:.6f})")

print(f"\n" + "=" * 60)
print("Debug complete!")
print("=" * 60)






