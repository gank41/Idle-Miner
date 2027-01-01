# Third-party notices

Idle Miner's original application source is released under **GNU GPL version 3.0**; see [LICENSE](LICENSE). Third-party code and system dependencies retain their own copyright notices and license terms. This notice does not replace their full license texts.

## XMRig 6.26.0

Idle Miner uses the upstream XMRig CPU mining engine. Its source notices license it under **GPL version 3 or later**. The pinned upstream source archive is included at `vendor/xmrig-6.26.0.tar.gz`. The source archive includes XMRig's license and component notices. The Mac app includes an XMRig license notice, and the release provides the matching upstream engine source.

This edition uses the [official Intel Mac binary](https://github.com/xmrig/xmrig/releases/tag/v6.26.0) with the developer signature applied during packaging. The build script verifies the upstream SHA-256 before signing.

- [Upstream source at v6.26.0](https://github.com/xmrig/xmrig/tree/v6.26.0)
- [XMRig license](https://github.com/xmrig/xmrig/blob/v6.26.0/LICENSE)

XMRig includes components such as RandomX and other bundled libraries with their own notices. Retain the complete upstream archive and its copyright/license files when redistributing; licensing the Idle Miner application under GPL-3.0 does not erase those terms. The normal configured 1% XMRig developer donation remains enabled. Provider fees are separate.

## Sparkle 2.10.1

The update mechanism uses [Sparkle](https://github.com/sparkle-project/Sparkle/releases/tag/2.10.1). The build verifies the pinned release archive before embedding the framework and its helpers. See [Sparkle’s license and notices](macOS/Resources/Sparkle-LICENSE.txt).
