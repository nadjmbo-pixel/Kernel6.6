# ROM analysis inputs

## Owner-provided Google Drive folder
https://drive.google.com/drive/folders/1ALew8wFYa4cDt6bAzhOAbkBVcOf1tXdI

The folder is supplied by the owner for this project. The OpenCode runtime must verify access before attempting downloads. If access is denied, ask the owner to set **General access → Anyone with the link → Viewer**, or authenticate through the user's own Google Drive session. Do not ask for passwords, session cookies, OAuth tokens, or private credentials in chat or repository files.

## Reported ROM identity
- Filename previously reported: `HyperOS_Rosemary_OS4.0.8.XBNMIXM.D02_hybrid_fastboot.zip`
- Reported compressed size: about 5.05 GB
- Reported uncompressed size: about 6.72 GB
- Reported build family: `OS4.0.8.0.XBNMIXM`

These are metadata previously observed from the share page; the archive itself has not yet been independently inventoried in this repository. Do not claim that its contents have been inspected until files are downloaded and hashed.

## Required inventory
Create `reports/ROM_INVENTORY.md` with:
- Exact archive filename, size, checksum (SHA-256), and access method.
- Complete archive file listing.
- Presence/absence and hashes of boot, vendor_boot, dtbo, vbmeta, vendor_dlkm, super/vendor images.
- Boot image header version, page size, cmdline, OS version, patch level, ramdisk details.
- Partition layout and relevant fastboot script metadata.
- DTB/DTBO extraction and identification.
- Kernel release string and config evidence if extractable.
- Vendor modules inventory, vermagic, dependencies, signer, and module locations.
- AVB/vbmeta details.

Do not upload large proprietary ROM images into this Git repository. Keep them in the owner's Drive or a secure build workspace. Store only metadata, hashes, logs, and small permitted text reports here.
