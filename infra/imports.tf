// The original manually-created pine-stage instance was terminated during the
// shutdown run-through (see README cli commands), so there is nothing to
// import for the instance or its security group - terraform will create fresh
// ones on apply.
//
// Its Elastic IP (18.204.66.123, eipalloc-09a2a12d4c0432073) is still
// allocated though, so we adopt it to keep the same static IP for stage.
// terraform will attach it to the new aws_instance.pine_stage on apply.

import {
  to = aws_eip.pine_stage
  id = "eipalloc-09a2a12d4c0432073"
}
