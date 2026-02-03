#!/usr/bin/env python3
"""
Simple Agora video publisher - captures from camera with cv2 and publishes to channel.
"""
import cv2
import time
import signal
import argparse
import numpy as np

from agora.rtc.agora_service import AgoraService
from agora.rtc.agora_base import (
    AgoraServiceConfig,
    RTCConnConfig,
    RtcConnectionPublishConfig,
    VideoPublishType,
    AudioPublishType,
    ExternalVideoFrame,
)
from agora.rtc.rtc_connection_observer import IRTCConnectionObserver


class MyObserver(IRTCConnectionObserver):
    def __init__(self):
        self.connected = False
    
    def on_connected(self, conn, info, reason):
        print(f"Connected! channel={info.channel_id} user={info.local_user_id}")
        self.connected = True
    
    def on_disconnected(self, conn, info, reason):
        print(f"Disconnected reason={reason}")
        self.connected = False
    
    def on_connecting(self, conn, info, reason):
        print(f"Connecting... reason={reason}")
    
    def on_connection_failure(self, conn, info, reason):
        print(f"Connection FAILED: {reason}")
    
    def on_user_joined(self, conn, user_id):
        print(f"User joined: {user_id}")
    
    def on_user_left(self, conn, user_id, reason):
        print(f"User left: {user_id}")
    
    def on_error(self, conn, error, msg):
        print(f"ERROR: {error} - {msg}")
    
    def on_token_privilege_will_expire(self, conn, token):
        print("Token expiring soon")
    
    def on_token_privilege_did_expire(self, conn):
        print("Token expired!")


def main():
    parser = argparse.ArgumentParser(description="Simple Agora Video Publisher")
    parser.add_argument("--appId", required=True, help="Agora App ID")
    parser.add_argument("--channelId", required=True, help="Channel name")
    parser.add_argument("--userId", default="cv2_publisher", help="User ID")
    parser.add_argument("--token", default="", help="Token")
    parser.add_argument("--camera", type=int, default=0, help="Camera index")
    parser.add_argument("--width", type=int, default=640, help="Width")
    parser.add_argument("--height", type=int, default=480, help="Height")
    parser.add_argument("--fps", type=int, default=15, help="FPS")
    parser.add_argument("--test", action="store_true", help="Use test pattern instead of camera")
    args = parser.parse_args()

    # Init Agora
    print("Initializing Agora...")
    service = AgoraService()
    ret = service.initialize(AgoraServiceConfig(
        appid=args.appId,
        enable_video=1,
        enable_audio_processor=0,
        enable_audio_device=0,
        use_string_uid=1,
    ))
    print(f"Service initialized: {ret}")

    # Create connection
    conn_config = RTCConnConfig(
        auto_subscribe_audio=0,
        auto_subscribe_video=0,
    )
    pub_config = RtcConnectionPublishConfig(
        is_publish_audio=False,
        is_publish_video=True,
        video_publish_type=VideoPublishType.VIDEO_PUBLISH_TYPE_YUV,
    )
    
    conn = service.create_rtc_connection(conn_config, pub_config)
    print(f"Connection created: {conn}")
    
    observer = MyObserver()
    ret = conn.register_observer(observer)
    print(f"Observer registered: {ret}")
    
    # Connect
    print(f"Joining channel {args.channelId} as {args.userId}...")
    ret = conn.connect(args.token, args.channelId, args.userId)
    print(f"Connect returned: {ret}")
    
    # Wait for connection
    print("Waiting for connection (10s timeout)...")
    for i in range(100):
        if observer.connected:
            break
        if i % 10 == 0:
            print(f"  waiting... {i/10}s")
        time.sleep(0.1)
    
    if not observer.connected:
        print("Failed to connect! Check your App ID and network.")
        conn.disconnect()
        conn.release()
        service.release()
        return
    
    # Publish video
    conn.publish_video()
    print("Video published")
    
    # Open camera or use test pattern
    cap = None
    width = args.width
    height = args.height
    
    if not args.test:
        print(f"Opening camera {args.camera}...")
        cap = cv2.VideoCapture(args.camera)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_FPS, args.fps)
        
        if not cap.isOpened():
            print("Failed to open camera! Use --test for test pattern.")
            return
        
        # Check actual resolution
        ret, test_frame = cap.read()
        if ret:
            cam_h, cam_w = test_frame.shape[:2]
            if cam_w != width or cam_h != height:
                print(f"Camera: {cam_w}x{cam_h} -> resizing to {width}x{height}")
            else:
                print(f"Camera: {width}x{height}")
    else:
        print(f"Test pattern: {width}x{height}")
    
    running = True
    def stop(sig, frame):
        nonlocal running
        running = False
    signal.signal(signal.SIGINT, stop)
    
    print(f"\nStreaming {width}x{height}@{args.fps}fps... Ctrl+C to stop\n")
    
    frame_count = 0
    start = time.time()
    
    while running and observer.connected:
        if cap:
            ret, frame = cap.read()
            if not ret:
                continue
            # Resize if needed
            if frame.shape[1] != width or frame.shape[0] != height:
                frame = cv2.resize(frame, (width, height))
            # Convert BGR to YUV I420
            yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV_I420)
        else:
            # Generate test pattern - cycling colors (YUV I420 format)
            y_val = (frame_count * 3) % 256
            u_val = ((frame_count * 2) + 128) % 256
            v_val = ((frame_count * 5) + 64) % 256
            
            y_size = width * height
            uv_size = (width // 2) * (height // 2)
            
            yuv = np.concatenate([
                np.full(y_size, y_val, dtype=np.uint8),
                np.full(uv_size, u_val, dtype=np.uint8),
                np.full(uv_size, v_val, dtype=np.uint8)
            ])
        
        # Send frame (buffer must be bytearray, not bytes)
        video_frame = ExternalVideoFrame(
            type=1,  # raw data
            format=1,  # I420
            buffer=bytearray(yuv.tobytes()),
            stride=width,
            height=height,
            timestamp=int(time.time() * 1000),
        )
        conn.push_video_frame(video_frame)
        
        frame_count += 1
        if frame_count % args.fps == 0:
            elapsed = time.time() - start
            print(f"  {frame_count} frames, {frame_count/elapsed:.1f} fps")
        
        # Pace frames
        time.sleep(1.0 / args.fps)
    
    # Cleanup
    print("\nStopping...")
    if cap:
        cap.release()
    conn.unpublish_video()
    conn.disconnect()
    conn.release()
    service.release()
    print("Done")


if __name__ == "__main__":
    main()
