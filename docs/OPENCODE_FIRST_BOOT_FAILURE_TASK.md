# OPENCODE TASK — Kernel 6.6 Boot Failure (rosemary)

## تعليمات التنفيذ
ابدأ من هذه المهمة مباشرة داخل المستودع `nadjmbo-pixel/Kernel6.6`. هذه هي المشاكل التي تمنع إقلاع النظام بشكل سليم. أريد معالجة السبب الجذري أولاً، ثم إكمال إصلاح جميع المشاكل المدرجة أدناه، وليس الاكتفاء بشرحها أو إعطاء خطوات عامة.

- افحص الشجرة الحالية وسجل البناء والملفات المتاحة قبل تعديل أي شيء.
- لا تبدأ من الصفر ولا تستبدل تغييرات المشروع الحالية.
- لا تعتبر أي فرضية حقيقة من دون دليل من ملف أو سجل أو مخرج أمر.
- ابدأ بمشكلة AccECN/netd الأساسية؛ لا تنتقل إلى المشاكل الثانوية قبل إثبات معالجة السبب الأساسي.
- نفّذ التحليل والتعديلات البرمجية اللازمة، وقدّم patch/diff واضحاً مع شرح الدليل لكل تغيير.
- لا تعدّل netd لتجاهل الخطأ، ولا تزيّف إصدار النواة كحل نهائي، ولا تعطّل SELinux.
- **ممنوع التفليش أو تشغيل build جديد قبل عرض التشخيص والـpatch عليّ والحصول على موافقتي.** يمكن إجراء فحص الشجرة وتحليل السجلات والتهيئة دون ذلك.
- إذا كان هناك ملف ناقص، اطلب اسمه تحديداً ولا تخمّن محتواه.
- بعد إصلاح السبب الأساسي، عالج المشاكل الثانوية واحدة تلو الأخرى، ثم افحص كل برامج netd الإلزامية لتجنب ظهور فشل تالٍ.
- لا تدّعِ أن المشكلة حُلّت حتى تتوفر أدلة تحقق فعلية.

## المهمة
أنت مهندس Linux Kernel 6.6 وAndroid eBPF. المشروع: `nadjmbo-pixel/Kernel6.6` (آخر بناء Run `52532606051`).
الجهاز: Redmi Note 10S (rosemary / MT6785)، ROM: `OS4.0.8.0.XBNMIXM` (Android 17، `CP2A.260605.016`).
النواة: `6.6.144-android15-8-rosemary-g2e2a4183fe1a-dirty`.

## المشكلة الأساسية (مثبتة من الملفات)
1. النواة تقلع، و`bpfloader` يخرج بـ0 ويطبع `NetBpfLoad: success`.
2. `/system/bin/netd oneshot` (خدمة `netd1shot`) ينهار بـ`SIGABRT` من `libnetd_updatable_init` في `libnetd_updatable.so`.
3. الرسالة المستخرجة من ذاكرة tombstone_18 إلى tombstone_25 (متطابقة في الثمانية):
   `libnetd_updatable_init: Failed: Failed to get program from /sys/fs/bpf/netd_shared/prog_netd_sockops_accecn_option: No such file or directory`
4. `init` يعيد التشغيل بسبب `netd1shot-fail`.

الاستنتاج المدعوم: برنامج BPF من نوع sockops الخاص بـAccECN غير مثبّت (pinned)، بينما `netd` يشترطه. لا يزال سبب عدم تثبيته (تخطي المحمّل أو رفض verifier أو نقص دعم النواة) بحاجة إلى إثبات.

## ما يجب فعله بالترتيب
1. استخرج من ROM نفسها (لا من AOSP main) ملفات `/apex/com.android.tethering`: كائن netd BPF (`etc/bpf/.../netd*.o`) و`netbpfload` و`libnetd_updatable.so`.
2. باستخدام `llvm-objdump` و`llvm-readelf` و`bpftool` حدد لبرنامج `sockops_accecn_option`:
   - نطاق إصدار النواة (min/max KVER)، وهل هو optional.
   - أنواع attach وhelpers وkfuncs وحقول `bpf_sock_ops` والخيارات التي يستخدمها.
   - الشرط الذي تطلبه `libnetd_updatable.so` قبل الوصول إليه.
3. حدد لماذا لم يُثبَّت: هل تخطّاه المحمّل، أم رفضه الـverifier، أم ينقص النواة دعم؟ في السجل حُجبت 108 أسطر من netbpfload بسبب ratelimit، لذا اطلب مني logcat أو أضف `printk.devkmsg=on` للبناء التشخيصي القادم.
4. إن كان السبب نقصاً في النواة: ابحث عن commits الخاصة بـAccECN/sockops في Android Common Kernel، وانقل أقل مجموعة لازمة منها إلى شجرتنا. انتبه للـKMI وتوافق الوحدات. اذكر hash كل commit ولا تخترع أي commit.
5. راجع `.config` الناتج فعلاً من البناء (BPF, BPF_SYSCALL, BPF_JIT, CGROUP_BPF, DEBUG_INFO_BTF, خيارات TCP)، ولا تغيّر خياراً إلا بدليل من الخطوة 2.
6. تحقق من بقية برامج netd الإلزامية على هذا الإصدار كي لا يظهر فشل مشابه بعد إصلاح الأول.

## مشاكل ثانوية (بعد الأساسية، ولا تعتبرها سبباً دون دليل)
- `BpfLoader-rs`: فشل `timeInState.bpf` و`dmabuf/dmabufIter.bpf` بـ`os error 3`، و`taskRename.bpf` غير موجود.
- `WARNING kernel/irq/manage.c:795 enable_irq` يتكرر 3 مرات عند 1.25s: حدد الـdriver من call trace.
- `WARNING kernel/time/tick-sched.c` عند إعادة التشغيل.
- `Problem parsing in-kernel X.509 certificate list`.
- ROM ينفذ `ksud resetprop -n -d ro.bpf.kver_override` ويفشل (`init.rc` سطر 1905).
- `vold` يفشل بعد بدء الإغلاق (الأرجح أنه نتيجة لا سبب).

## مشكلة منفصلة على نواة 4.19.325-hyperkernel
tombstone_00–17 و26–31: انهيار `zygote64` متكرر كل 12 ثانية تقريباً:
`selinux_android_setcontext(1001, 0, "default:privapp:targetSdkVersion=36:partition=system_ext:complete", "com.mediatek.ims") failed`
حقق فيها من `seapp_contexts` وsepolicy في ROM وسجل SELinux. لا تفترض أنها من النواة 6.6، ولا تعطّل SELinux.

## المخرجات المطلوبة
1. السبب الجذري مع الدليل.
2. الـpatch (diff) والملفات المعدلة.
3. طريقة التحقق: وجود `prog_netd_sockops_accecn_option` في `/sys/fs/bpf/netd_shared/`، وخروج `netd1shot` بنجاح، ووصول `sys.boot_completed=1`.
4. جدول حالة لكل مشكلة: مثبتة/غير مثبتة، السبب، الدليل، والإصلاح المقترح أو المنفذ.
5. قائمة الملفات أو السجلات الناقصة المطلوبة مني، إن وجدت.

**ابدأ الآن بفحص المشروع وتشخيص السبب الأساسي، ثم حضّر أول patch للمراجعة. لا تبنِ ولا تفلّش قبل موافقتي.**
