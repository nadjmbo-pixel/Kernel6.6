# KernelSU-Next integration

Candidate repository: https://github.com/ShinkaiProject/KernelSU-Next
Candidate branch: `rosemary-6.6`

The branch was found in the repository branch listing, but its current commit and compatibility must be re-verified when fetched.

## Rules
- First build the unmodified kernel successfully.
- Inspect the KernelSU-Next documentation and integration scripts at the pinned commit.
- Confirm the correct integration method for this kernel tree and its build system.
- Apply integration in a separate commit/patch.
- Rebuild and compare artifacts.
- Do not claim root support until the resulting kernel has been tested on the target device.
- Do not modify the user's live root setup or flash anything.
