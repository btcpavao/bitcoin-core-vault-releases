#!/usr/bin/env python3
"""Inert native Advanced page/shell geometry proof: actual UI source, synthetic rows.

No disk model/probe/jobs or native partition actions are linked. The fixture extracts
the shipped constructor UI prefix and shipped shell/navigation/header presentation.
Run with --prepare-only on the host, then --compile-run in an isolated Qt builder.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile


def assignment(path, name):
    for n in ast.walk(ast.parse(path.read_text())):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            return ast.literal_eval(n.value)
    raise RuntimeError(f"Missing literal {name}: {path}")


def prepare(source, artifacts, *, branding=None):
    source, artifacts = Path(source), Path(artifacts)
    artifacts.mkdir(parents=True, exist_ok=True)
    native = source / "tools/core-vault/calamares"
    branding = Path(branding) if branding is not None else source / "config/includes.chroot/etc/calamares/branding/core-offline"
    page_path = native / "shared/PartitionPage.cpp"
    page = page_path.read_text()
    start = page.index("\n{", page.index("PartitionPage::PartitionPage(")) + 2
    stop = page.index("\n    connect(m_create,", start)
    ui = page[start:stop]
    if "QTreeWidget" not in ui or "coreRevertPartitions" not in ui:
        raise RuntimeError("Unexpected Advanced constructor shape")
    shell = assignment(native / "visual_polish.py", "SHELL")
    nav = assignment(native / "visual_polish.py", "NAVIGATION")
    header = assignment(native / "base_patch.py", "replacement_body")
    # Exact presentation transformations applied by visual_polish.window().
    header = header.replace("layout->setContentsMargins(16, 6, 16, 6);",
                            "layout->setContentsMargins(16, 0, 16, 0);")
    header = header.replace("box->setFixedHeight(154);", "box->setFixedHeight(162);")
    # Keep the actual header/step styles; bind its model to the Disk step.
    header = header.replace("    auto* vm = Calamares::ViewManager::instance();\n", "")
    header = header.replace("[vm, step1, step2, step3]", "[step1, step2, step3]")
    header = header.replace("const int current = vm->currentStepIndex();", "const int current = 1;")
    header = header.replace(
        "    QObject::connect(vm, &Calamares::ViewManager::currentStepChanged, box, updateSteps);\n", "")
    for old in ["/etc/calamares/branding/core-offline", "/etc/calamares/branding/core-node"]:
        shell = shell.replace(old, "QA_ASSET_ROOT")
        header = header.replace(old, "QA_ASSET_ROOT")
    shell = shell.replace("QPixmap(", "assetPixmap(")
    header = header.replace("QPixmap(", "assetPixmap(")
    assets = artifacts / "assets"
    assets.mkdir(exist_ok=True)
    for image in branding.iterdir():
        if image.suffix in {".png", ".svg"}:
            shutil.copyfile(image, assets / image.name)
    status = re.search(r'tr\("(Select a partition and choose Edit to install there\.[^"]*)"\)', page)
    if status is None:
        raise RuntimeError("Cannot locate actual default Advanced warning")
    status_text = status.group(1).replace("%1", "Node")
    # Product text comes from the runtime default status, only the model placeholder is resolved.
    code = r'''
#include <QApplication>
#include <QLabel>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGridLayout>
#include <QFormLayout>
#include <QPushButton>
#include <QComboBox>
#include <QTreeWidget>
#include <QHeaderView>
#include <QStackedWidget>
#include <QScrollArea>
#include <QScrollBar>
#include <QStandardItemModel>
#include <QResizeEvent>
#include <QShowEvent>
#include <QTimer>
#include <QStyle>
#include <QFile>
#include <QFileInfo>
#include <QImageReader>
#include <QJsonObject>
#include <QJsonArray>
#include <QJsonDocument>
#include <QDir>
#include <QScreen>
#include <QPixmap>
#include <QtMath>
#include <QToolButton>
#include <iostream>
#include <stdexcept>
static QString assetRoot;
static QPixmap assetPixmap(QString path) {
    return QPixmap(path.replace("QA_ASSET_ROOT",assetRoot));
}
static QPixmap coreOfflineCrispPixmap(QString path, int logicalW, int logicalH, qreal dpr) {
    const qreal safeDpr = dpr > 1.0 ? dpr : 1.0;
    const int physW = qMax(1, qRound(logicalW * safeDpr));
    const int physH = qMax(1, qRound(logicalH * safeDpr));
    QString assetPath = path.replace("QA_ASSET_ROOT", assetRoot);
    if (assetPath.endsWith(QStringLiteral(".png"))) {
        const QString svgPath = assetPath.left(assetPath.size() - 4) + QStringLiteral(".svg");
        if (QFileInfo::exists(svgPath))
            assetPath = svgPath;
    }
    QImageReader reader(assetPath);
    if (reader.canRead()) {
        const QSize natural = reader.size();
        if (natural.isValid() && !natural.isEmpty()) {
            const qreal aspect = static_cast<qreal>(natural.width()) / natural.height();
            int fitW = physW;
            int fitH = physH;
            if (static_cast<qreal>(physW) / physH > aspect) {
                fitW = qMax(1, qRound(physH * aspect));
            } else {
                fitH = qMax(1, qRound(physW / aspect));
            }
            if (assetPath.endsWith(QStringLiteral(".svg")))
                reader.setScaledSize(QSize(fitW * 4, fitH * 4));
            QImage image = reader.read();
            if (!image.isNull()) {
                QPixmap pm = QPixmap::fromImage(
                    image.scaled(fitW, fitH, Qt::IgnoreAspectRatio, Qt::SmoothTransformation));
                pm.setDevicePixelRatio(safeDpr);
                return pm;
            }
        }
    }
    QPixmap fallback(assetPixmap(path));
    if (fallback.isNull())
        return fallback;
    QPixmap pm = fallback.scaled(physW, physH, Qt::KeepAspectRatio, Qt::SmoothTransformation);
    pm.setDevicePixelRatio(safeDpr);
    return pm;
}
''' + shell + nav + "\nstatic QWidget* installerHeader(QWidget* parent) {\n" + header + r'''
struct FakeCore {
    QStandardItemModel* model;
    QStandardItemModel* deviceModel() { return model; }
};
class PartitionPage : public QWidget {
public:
    QComboBox* m_drive=nullptr;
    QTreeWidget* m_table=nullptr;
    QPushButton *m_create=nullptr, *m_edit=nullptr, *m_erase=nullptr;
    QLabel* m_status=nullptr;
    explicit PartitionPage(QWidget* parent=nullptr) : QWidget(parent) {
        auto* model=new QStandardItemModel(this);
        model->appendRow(new QStandardItem("ATA Synthetic QA Disk — 298.09 GiB (/dev/sda)"));
        FakeCore fixture{model}; auto* core=&fixture;
''' + ui + r'''
        // The fixture supplies values only. No engine callbacks or disk paths execute.
        m_status->setText(QString::fromUtf8(R"STATUS(''' + status_text + r''')STATUS"));
        const QList<QStringList> rows={
            {"/dev/sda1 — Existing data","64.00 GiB","ext4","","No"},
            {"/dev/sda2 — BIOS boot","2.00 MiB","unformatted","","No"},
            {"/dev/sda3 — BitcoinCoreVault","202.09 GiB","ext4","/","Yes"},
            {"/dev/sda4 — BitcoinCoreNodeReserved","32.00 GiB","unformatted","","No"},
            {"Unallocated space","1.00 MiB","—","","No"}};
        for(const auto& r:rows) new QTreeWidgetItem(m_table,r);
        m_table->setCurrentItem(m_table->topLevelItem(2));
    }
};
static QRect rr(QWidget* widget,QWidget* root) {
    return QRect(widget->mapTo(root,QPoint(0,0)),widget->size());
}
static QJsonArray rect(QRect r) {return {r.x(),r.y(),r.width(),r.height()};}
static void flush(QApplication& app) {
    for(int i=0;i<4;++i) app.processEvents();
}
static bool clipsContain(QWidget* w,QWidget* stop) {
    QRect r=w->rect();
    for(QWidget* p=w;p && p!=stop;p=p->parentWidget()) {
        if(!p->isVisible() || !p->rect().contains(r)) return false;
        if(!p->parentWidget()) return false;
        r.translate(p->pos());
    }
    return stop->rect().contains(r);
}
static QRect clippedRect(QWidget* w,QWidget* root) {
    QRect r=rr(w,root);
    for(QWidget* p=w->parentWidget();p;p=p->parentWidget()) {
        r=r.intersected(rr(p,root));
        if(p==root) break;
    }
    return r;
}
static bool hitTest(QWidget* w,QWidget* root) {
    const QPoint pt=w->mapTo(root,w->rect().center());
    QWidget* hit=root->childAt(pt);
    return hit==w || (hit && w->isAncestorOf(hit));
}
static QJsonObject measure(QWidget& outer,CoreVaultWizardSurface* shell,PartitionPage* page,
                           QStackedWidget* managerStack,QWidget* nav,QApplication& app) {
    QJsonObject result;
    result["outer"]=rect(outer.rect()); result["shell"]=rect(rr(shell,&outer));
    result["manager"]=rect(rr(shell->page,&outer)); result["advanced"]=rect(rr(page,&outer));
    result["header"]=rect(rr(shell->header,&outer)); result["navigation"]=rect(rr(nav,&outer));
    result["footer"]=rect(rr(shell->footer,&outer));
    result["compact"]=shell->property("coreVaultCompact").toBool();
    result["page_minimum_hint"]=QJsonArray{page->minimumSizeHint().width(),page->minimumSizeHint().height()};
    result["page_layout_height_for_width"]=page->layout()->totalHeightForWidth(page->width());
    result["device_pixel_ratio"]=outer.devicePixelRatioF();
    result["logical_window_size"]=QJsonArray{outer.width(),outer.height()};
    result["physical_bitmap_size"]=QJsonArray{outer.grab().width(),outer.grab().height()};
    result["qt_scale_factor"]=qEnvironmentVariable("QT_SCALE_FACTOR");
    result["font_pixel_size"]=page->font().pixelSize();
    const QRect table=rr(page->m_table,&outer);
    result["table"]=rect(table); result["table_visible"]=rect(clippedRect(page->m_table,&outer)); result["table_header"]=rect(rr(page->m_table->header(),&outer));
    result["table_viewport"]=rect(rr(page->m_table->viewport(),&outer));
    QJsonArray failures,buttonResults;
    auto fail=[&](const QString& s){failures.append(s);};
    if(!outer.rect().contains(rr(nav,&outer))) fail("Navigation leaves the window");
    if(!outer.rect().contains(rr(shell->footer,&outer))) fail("Footer leaves the window");
    if(rr(nav,&outer).intersects(rr(shell->footer,&outer))) fail("Navigation overlaps footer");
    if(rr(shell->header,&outer).intersects(rr(shell->page,&outer))) fail("Header overlaps page");
    for(const char* name:{"coreCreateLayout","coreEditPartition","coreEraseDisk","coreRevertPartitions"}) {
        auto* b=page->findChild<QPushButton*>(QString::fromLatin1(name));
        if(!b) throw std::runtime_error("Missing actual Advanced action");
        const QRect br=rr(b,&outer);
        const bool overlap=br.intersects(clippedRect(page->m_table,&outer));
        const bool visible=clipsContain(b,&outer), hit=hitTest(b,&outer);
        // Main Advanced actions must remain reachable without scrolling the body.
        for(QWidget* p=b->parentWidget();p && p!=page;p=p->parentWidget())
            if(qobject_cast<QScrollArea*>(p)) fail(QString::fromLatin1(name)+" is inside scroll content");
        QJsonObject item{{"name",QString::fromLatin1(name)},{"rect",rect(br)},
            {"overlap_table",overlap},{"reachable",visible},{"hit_target",hit}};
        buttonResults.append(item);
        if(overlap) fail(QString::fromLatin1(name)+" overlaps the partition table");
        if(br.top()<clippedRect(page->m_table,&outer).bottom()) fail(QString::fromLatin1(name)+" is not below the partition table");
        if(!visible || !hit) fail(QString::fromLatin1(name)+" is not reachable");
    }
    result["buttons"]=buttonResults;
    QJsonArray scrolls;
    for(auto* scroll:page->findChildren<QScrollArea*>()) {
        auto* bar=scroll->verticalScrollBar();
        const bool needed=scroll->widget()->height()>scroll->viewport()->height();
        scrolls.append(QJsonObject{{"name",scroll->objectName()},
            {"rect",rect(rr(scroll,&outer))},{"viewport",rect(rr(scroll->viewport(),&outer))},
            {"content",rect(rr(scroll->widget(),&outer))},{"bar_visible",bar->isVisible()},
            {"bar_range",QJsonArray{bar->minimum(),bar->maximum()}},{"needed",needed}});
        if(needed && (bar->maximum()<=0 || !bar->isVisible())) fail("Overflow content has no visible vertical scrollbar");
    }
    result["body_scrolls"]=scrolls;
    // Each row must be reachable within the real table viewport by its own scrollbar.
    bool rowReachable=true;
    for(int i=0;i<page->m_table->topLevelItemCount();++i) {
        auto* row=page->m_table->topLevelItem(i);
        page->m_table->scrollToItem(row,QAbstractItemView::PositionAtCenter); flush(app);
        const QRect item=page->m_table->visualItemRect(row);
        const QRect usable=page->m_table->viewport()->rect();
        for(QWidget* p=page->m_table->parentWidget();p;p=p->parentWidget()) {
            if(auto* scroll=qobject_cast<QScrollArea*>(p)) {
                const QPoint center=page->m_table->viewport()->mapTo(scroll->widget(),item.center());
                scroll->ensureVisible(center.x(),center.y(),2,item.height()/2+2); flush(app);
            }
        }
        const QRect rowGlobal(page->m_table->viewport()->mapTo(&outer,item.topLeft()),item.size());
        const QRect seen=clippedRect(page->m_table->viewport(),&outer);
        if(item.height()<1 || item.top()<0 || item.bottom()>usable.bottom()
            || rowGlobal.top()<seen.top() || rowGlobal.bottom()>seen.bottom()) rowReachable=false;
    }
    page->m_table->scrollToTop();
    result["all_rows_reachable"]=rowReachable;
    if(!rowReachable) fail("A table row cannot be revealed fully");
    bool statusReachable=clipsContain(page->m_status,&outer);
    if(!statusReachable) {
        for(QWidget* p=page->m_status->parentWidget();p;p=p->parentWidget()) {
            if(auto* scroll=qobject_cast<QScrollArea*>(p)) {
                scroll->ensureWidgetVisible(page->m_status,2,2); flush(app);
                statusReachable=clipsContain(page->m_status,&outer);
            }
        }
    }
    result["status"]=rect(rr(page->m_status,&outer)); result["status_reachable"]=statusReachable;
    if(!statusReachable) fail("Status warning is clipped");
    if(page->m_status->height()<page->m_status->heightForWidth(page->m_status->width()))
        fail("Status warning height is smaller than its wrapped text");
    // Return to table top and verify its header and first row remain visibly reachable.
    for(auto* scroll:page->findChildren<QScrollArea*>()) {scroll->verticalScrollBar()->setValue(0);}
    flush(app);
    for(QWidget* p=page->m_table->parentWidget();p;p=p->parentWidget()) {
        if(auto* scroll=qobject_cast<QScrollArea*>(p)) {
            scroll->ensureWidgetVisible(page->m_table->header(),2,2); flush(app);
        }
    }
    const bool tableHeader=clipsContain(page->m_table->header(),&outer);
    result["table_header_reachable"]=tableHeader;
    if(!tableHeader) fail("Table header is clipped");
    for(const char* name:{"view-button-back","view-button-next","view-button-cancel"}) {
        auto* b=nav->findChild<QPushButton*>(QString::fromLatin1(name));
        if(!b || !clipsContain(b,&outer) || !hitTest(b,&outer))
            fail(QString::fromLatin1(name)+" is not reachable");
    }
    for(const char* name:{"coreCreateLayout","coreEditPartition","coreEraseDisk","coreRevertPartitions"}) {
        auto* b=page->findChild<QPushButton*>(QString::fromLatin1(name));
        if(!clipsContain(b,&outer) || !hitTest(b,&outer))
            fail(QString::fromLatin1(name)+" is not reachable after body scroll");
        if(rr(b,&outer).intersects(clippedRect(page->m_table,&outer)))
            fail(QString::fromLatin1(name)+" overlaps the table after body scroll");
    }
    result["failures"]=failures; result["status_result"]=failures.isEmpty()?"PASS":"FAIL";
    return result;
}
int main(int argc,char** argv) {
    QApplication app(argc,argv);
    if(argc!=3) throw std::runtime_error("Expected runtime stylesheet and evidence directory");
    QFile f(argv[1]); if(!f.open(QIODevice::ReadOnly)) throw std::runtime_error("Cannot read stylesheet");
    assetRoot=QFileInfo(QString::fromLocal8Bit(argv[1])).absolutePath()+"/assets";
    if(assetPixmap("QA_ASSET_ROOT/bitcoin.png").isNull() || assetPixmap("QA_ASSET_ROOT/debian.png").isNull())
        throw std::runtime_error("Actual branding PNGs must load for faithful header/footer geometry");
    app.setStyleSheet(QString::fromUtf8(f.readAll()).replace("QA_ASSET_ROOT",assetRoot));
    const QString out=QString::fromLocal8Bit(argv[2]); QDir().mkpath(out);
    QWidget outer; auto* outside=new QVBoxLayout(&outer);
    outside->setContentsMargins(0,0,0,0); outside->setSpacing(0);
    auto* manager=new QWidget; manager->setObjectName("viewManager");
    auto* ml=new QVBoxLayout(manager); ml->setContentsMargins(0,0,0,0);
    auto* stack=new QStackedWidget(manager); stack->setObjectName("viewManagerStack");
    stack->setContentsMargins(0,0,0,0); ml->addWidget(stack);
    // The upstream partition module has a stacked wrapper registered by ViewManager.
    auto* partition=new QStackedWidget;
    auto* advanced=new PartitionPage(partition); partition->addWidget(advanced);
    stack->addWidget(partition);
    partition->layout()->setContentsMargins(10,10,10,10);
    auto* nav=new QWidget; auto* row=new QHBoxLayout;
    for(const auto pair:QList<QPair<QString,QString>>{{"Back","view-button-back"},
            {"Continue","view-button-next"},{"Cancel","view-button-cancel"}}) {
        auto* b=new QPushButton(pair.first,nav); b->setObjectName(pair.second); row->addWidget(b);
    }
    coreVaultInstallNavigationSlots(nav,row); nav->setLayout(row);
    auto* shell=new CoreVaultWizardSurface(&outer,installerHeader(nullptr),manager,nav);
    outside->addWidget(shell); shell->setStep(1);
    QJsonArray measurements;
    for(const QSize size:{QSize(800,600),QSize(1024,600),QSize(1024,768),
            QSize(1366,768),QSize(1280,720),QSize(1280,800),QSize(1093,614),QSize(960,540)}) {
        const QString only=qEnvironmentVariable("CORE_LAYOUT_CASE");
        if(!only.isEmpty() && only!=QString("%1x%2").arg(size.width()).arg(size.height())) continue;
        if(only.isEmpty() && size==QSize(960,540)) continue;
        for(auto* scroll:advanced->findChildren<QScrollArea*>()) scroll->verticalScrollBar()->setValue(0);
        outer.resize(size); outer.show(); flush(app); shell->arrange(); flush(app);
        auto result=measure(outer,shell,advanced,stack,nav,app);
        result["requested"]=QJsonArray{size.width(),size.height()};
        if(outer.size()!=size) {
            auto failures=result["failures"].toArray();
            failures.append("Window expanded beyond the requested viewport");
            result["failures"]=failures; result["status_result"]="FAIL";
        }
        const QString name=QString("%1x%2").arg(size.width()).arg(size.height());
        result["screenshot"]=name+".png"; outer.grab().save(out+"/"+name+".png");
        measurements.append(result);
        std::cout<<name.toStdString()<<" page="<<shell->page->width()<<"x"<<shell->page->height()
            <<" table="<<advanced->m_table->width()<<"x"<<advanced->m_table->height()
            <<" minimumHint="<<advanced->minimumSizeHint().height()
            <<" failures="<<result["failures"].toArray().size()<<std::endl;
    }
    QFile report(out+"/geometry.json"); if(!report.open(QIODevice::WriteOnly)) return 3;
    report.write(QJsonDocument(measurements).toJson(QJsonDocument::Indented));
    return 0;
}
'''
    (artifacts / "probe.cpp").write_text(code)
    style = (branding / "stylesheet.qss").read_text().replace("/etc/calamares/branding/core-offline", "QA_ASSET_ROOT")
    (artifacts / "runtime.qss").write_text(style)
    inputs = [page_path, native / "visual_polish.py", native / "base_patch.py", branding / "stylesheet.qss"]
    manifest = {"source": str(source), "inert": True, "disk_jobs_linked": False,
        "scope": "Actual Advanced constructor UI and native shell presentation; synthetic disk model and row data only",
        "inputs": {str(p.relative_to(source)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        "branding_assets": {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.iterdir()}}
    (artifacts / "inputs.json").write_text(json.dumps(manifest, indent=2)+"\n")
    return artifacts


def compile_run(artifacts, expect):
    artifacts = Path(artifacts)
    qt = next((q for q in ["Qt6Widgets", "Qt5Widgets"]
        if subprocess.run(["pkg-config", "--exists", q]).returncode == 0), None)
    if qt is None:
        raise RuntimeError("No native Qt Widgets development package")
    flags = shlex.split(subprocess.check_output(["pkg-config", "--cflags", "--libs", qt], text=True))
    subprocess.run(["g++", "-std=c++17", "-fPIC", str(artifacts/"probe.cpp"),
        "-o", str(artifacts/"probe"), *flags], check=True)
    with tempfile.TemporaryDirectory(prefix="advanced-ui-", dir=artifacts) as tmp:
        qa_home = Path(tmp); runtime=qa_home/"runtime"; runtime.mkdir(mode=0o700)
        env = {**os.environ, "QT_QPA_PLATFORM":"offscreen", "QT_SCALE_FACTOR":"1",
            "QT_AUTO_SCREEN_SCALE_FACTOR":"0", "XDG_CONFIG_HOME":str(qa_home/"config"),
            "XDG_CACHE_HOME":str(qa_home/"cache"), "XDG_RUNTIME_DIR":str(runtime)}
        env.pop("CORE_LAYOUT_CASE", None)
        subprocess.run([str(artifacts/"probe"), str(artifacts/"runtime.qss"), str(artifacts)],env=env,check=True)
        for subdir,scale,case in [("dpr125","1.25","1093x614"),("dpr2","2","960x540")]:
            scaled=artifacts/subdir; scaled.mkdir(exist_ok=True)
            env.update({"QT_SCALE_FACTOR":scale,"CORE_LAYOUT_CASE":case})
            subprocess.run([str(artifacts/"probe"), str(artifacts/"runtime.qss"), str(scaled)],env=env,check=True)
    results=sum([json.loads((artifacts/p/"geometry.json").read_text()) for p in [".","dpr125","dpr2"]],[])
    failed=[r for r in results if r["status_result"]!="PASS"]
    if expect=="pass" and failed: raise RuntimeError(f"{len(failed)} native layout cases failed")
    if expect=="baseline" and not any(any("overlaps the partition table" in f for f in r["failures"]) for r in results):
        raise RuntimeError("Baseline did not reproduce reported table/action overlap")
    print(json.dumps({"expect":expect,"cases":len(results),"failed_cases":len(failed)}))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    parser.add_argument("--artifacts",required=True,type=Path)
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--compile-run",action="store_true")
    parser.add_argument("--expect",choices=["baseline","pass"],default="pass")
    args=parser.parse_args()
    if args.source: prepare(args.source,args.artifacts)
    if args.compile_run or not args.prepare_only: compile_run(args.artifacts,args.expect)
