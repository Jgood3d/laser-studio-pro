"""Fixed camera (ceiling / frame): capture, optical calibration and workspace alignment to overlay the image of the
bed in the machine coordinates.

Modules:
- capture          opening a webcam, BGR frames (laser_common/camera/capture.py, shared with the Compagnon)
- lens_calibration distortion correction (chessboard or AprilTag)
- workspace_alignment  pixel → mm homography through engraved AprilTags
- storage          camera profiles (JSON per device)
- overlay          corrected + warped image ready for the 2D preview
"""
from laser_common.camera.capture import list_cameras, open_camera, CameraCapture
from laser_studio.camera.lens_calibration import (
    LensCalibration,
    calibrate_lens_from_images,
    undistort,
)
from laser_studio.camera.workspace_alignment import (
    WorkspaceAlignment,
    AlignmentTarget,
    generate_apriltag_targets,
    detect_apriltags,
    detect_apriltag_corners,
    compute_alignment,
    merge_detections,
    camera_height_mm,
    camera_pose_from_alignment,
    plane_inverse_at_height,
    compute_homography,
    pixel_to_mm,
    mm_to_pixel,
)
from laser_studio.camera.storage import CameraProfile, load_profile, save_profile, list_profiles

__all__ = [
    "list_cameras",
    "open_camera",
    "CameraCapture",
    "LensCalibration",
    "calibrate_lens_from_images",
    "undistort",
    "WorkspaceAlignment",
    "AlignmentTarget",
    "generate_apriltag_targets",
    "detect_apriltags",
    "detect_apriltag_corners",
    "compute_alignment",
    "merge_detections",
    "camera_height_mm",
    "camera_pose_from_alignment",
    "plane_inverse_at_height",
    "compute_homography",
    "pixel_to_mm",
    "mm_to_pixel",
    "CameraProfile",
    "load_profile",
    "save_profile",
    "list_profiles",
]
