# UI RENDERER MOVED
# 
# The TaskReportRenderer class has been moved to:
#   kernel/utils/ui_renderer.py
#
# Import from the new location:
#   from kernel.utils.ui_renderer import TaskReportRenderer
#   or
#   from kernel.utils import TaskReportRenderer
#
# This file is kept for backward compatibility during migration.

import warnings
warnings.warn(
    "ui_renderer has moved to kernel.utils.ui_renderer. "
    "Please update your imports.",
    DeprecationWarning,
    stacklevel=2
)

# Forward import for backward compatibility
from kernel.utils.ui_renderer import TaskReportRenderer

__all__ = ['TaskReportRenderer']
