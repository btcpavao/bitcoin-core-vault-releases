#!/usr/bin/python3
"""Exercise shipping Advanced editor focus with synthetic, non-writing Qt models.

The real PartitionPage constructor, selection, refresh, edit, setRoot, EFI reuse,
and erase-confirmation methods run unchanged. Only disk discovery/jobs and the
unrelated Create layout handler are stubbed. No block device is opened.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

import base_patch


def run(source, artifacts=None, prepare_only=False):
    cpp_path = source / "src/modules/partition/gui/PartitionPage.cpp"
    header_path = source / "src/modules/partition/gui/PartitionPage.h"
    cpp = cpp_path.read_text()
    # Keep the shipping focus/selection handlers verbatim. Creating layouts is
    # outside this regression and must never be reachable in the inert harness.
    cpp = base_patch.replace_function(cpp, "void PartitionPage::createLayout()",
                                      '    throw std::runtime_error("Unexpected Create layout");')
    cpp = cpp[cpp.index("using Calamares::Partition::PartitionIterator;"):]
    header = header_path.read_text().replace("#pragma once", "").replace("    Q_OBJECT\n", "")
    header = header.replace("private:", "public:")
    code = r'''
#include <QtWidgets>
#include <iostream>
#include <stdexcept>
#include <functional>
#define CORE_PRODUCT_NODE 0
static void require(bool value,const char* message) {
    if(!value) throw std::runtime_error(message);
}
class Partition;
class PartitionTable {
public:
    enum TableType { unknownTableType, gpt, msdos };
    enum Flag { None=0, Boot=1, BiosGrub=2 };
    Q_DECLARE_FLAGS(Flags,Flag)
    TableType tableType=gpt;
    QList<Partition*> parts;
    TableType type() const { return tableType; }
    const QList<Partition*>& children() const { return parts; }
};
Q_DECLARE_OPERATORS_FOR_FLAGS(PartitionTable::Flags)
#define KPM_PARTITION_FLAG(name) PartitionTable::name
class PartitionRole {
public:
    enum Role { Primary, Logical, Extended };
    Role role;
    explicit PartitionRole(Role value=Primary):role(value) {}
    bool has(Role value) const { return value==role; }
};
class FileSystem {
public:
    enum class Type { Fat32, Ext4, Apfs, Unformatted };
    Type value;
    explicit FileSystem(Type type):value(type) {}
    Type type() const { return value; }
    static QString nameForType(Type type) {
        if(type==Type::Fat32) return "fat32";
        if(type==Type::Ext4) return "ext4";
        if(type==Type::Apfs) return "apfs";
        return "unformatted";
    }
};
class Partition {
public:
    QString path,labelValue,mount,explicitType;
    qint64 first,last;
    FileSystem* fs;
    bool free=false,fresh=false,format=false;
    PartitionRole role;
    PartitionTable::Flags flags;
    Partition(QString name,qint64 start,qint64 bytes,FileSystem::Type type)
        :path(name),first(start),last(start+bytes/512-1),fs(new FileSystem(type)) {}
    ~Partition() { delete fs; }
    QString partitionPath() const { return path; }
    qint64 firstSector() const { return first; }
    qint64 lastSector() const { return last; }
    qint64 capacity() const { return (last-first+1)*512; }
    QString label() const { return labelValue; }
    const FileSystem& fileSystem() const { return *fs; }
    PartitionRole roles() const { return role; }
    void setRoles(PartitionRole value) { role=value; }
    void setType(const QString& value) { explicitType=value; }
    void deleteFileSystem() { delete fs; fs=nullptr; }
    void setFileSystem(FileSystem* value) { fs=value; }
};
class Device {
public:
    QString path;
    PartitionTable table;
    explicit Device(QString value):path(value) {}
    QString deviceNode() const { return path; }
    QString name() const { return "Synthetic Apple SSD"; }
    PartitionTable* partitionTable() { return &table; }
    qint64 logicalSize() const { return 512; }
};
namespace FileSystemFactory {
FileSystem* create(FileSystem::Type type,qint64,qint64,qint64) { return new FileSystem(type); }
}
namespace Calamares { namespace Partition {
struct PartitionIterator {
    static auto begin(Device* device) { return device->table.parts.cbegin(); }
    static auto end(Device* device) { return device->table.parts.cend(); }
};
bool isPartitionFreeSpace(const ::Partition* p) { return p->free; }
bool isPartitionNew(const ::Partition* p) { return p->fresh; }
} }
namespace PartUtils {
bool isEfiSystem() { return true; }
bool isEfiBootable(const Partition* p) { return p->flags.testFlag(PartitionTable::Boot); }
}
namespace KPMHelpers {
bool isMSDOSPartition(PartitionTable::TableType type) { return type==PartitionTable::msdos; }
}
namespace PartitionInfo {
QString mountPoint(const Partition* p) { return p->mount; }
void setMountPoint(Partition* p,const QString& mount) { p->mount=mount; }
bool format(const Partition* p) { return p->format; }
void setFormat(Partition* p,bool value) { p->format=value; }
PartitionTable::Flags flags(const Partition* p) { return p->flags; }
}
class DeviceModel : public QAbstractListModel {
public:
    QList<Device*> devices;
    int rowCount(const QModelIndex& parent=QModelIndex()) const override {
        return parent.isValid()?0:devices.size();
    }
    QVariant data(const QModelIndex& index,int role=Qt::DisplayRole) const override {
        return role==Qt::DisplayRole && index.isValid() && index.row()<devices.size()
            ? QVariant(devices[index.row()]->path):QVariant();
    }
    Device* deviceForIndex(const QModelIndex& index) const {
        return index.isValid() && index.row()>=0 && index.row()<devices.size()
            ? devices[index.row()]:nullptr;
    }
};
class Config {};
class PartitionCoreModule {
public:
    DeviceModel model;
    int formats=0,tableCreates=0,reverts=0;
    QString bootPath;
    DeviceModel* deviceModel() { return &model; }
    // Suppress the real reservation subprocess; synthetic models have no disk.
    bool isDirty() const { return true; }
    bool hasRootMountPoint() const {
        for(auto* d:model.devices) for(auto* p:d->table.parts) if(p->mount=="/") return true;
        return false;
    }
    void setBootLoaderInstallPath(const QString& value) { bootPath=value; }
    void refreshPartition(Device*,Partition*) {}
    void formatPartition(Device*,Partition*) { ++formats; }
    void setPartitionFlags(Device*,Partition* p,PartitionTable::Flags flags) { p->flags=flags; }
    QString validateInstallPlan(const Config*) const { return {}; }
    QJsonObject installPlan(const Config*) const { return {{"mode","advanced"}}; }
    void createPartitionTable(Device*,PartitionTable::TableType) { ++tableCreates; }
    void revertAllDevices() {
        ++reverts;
        for(auto* d:model.devices) for(auto* p:d->table.parts) { p->mount.clear(); p->format=false; }
    }
};
''' + header + "\n" + cpp + r'''
static void pump() { QCoreApplication::processEvents(); }
static void key(QWidget* widget,Qt::Key value) {
    require(widget!=nullptr,"No focused widget for keyboard event");
    QKeyEvent down(QEvent::KeyPress,value,Qt::NoModifier);
    QKeyEvent up(QEvent::KeyRelease,value,Qt::NoModifier);
    QCoreApplication::sendEvent(widget,&down);
    QCoreApplication::sendEvent(widget,&up);
    pump();
}
struct Fixture {
    Config config;
    PartitionCoreModule core;
    Device disk{"/dev/nvme0n1"};
    Partition efi{"/dev/nvme0n1p1",2048,200*MiB,FileSystem::Type::Fat32};
    Partition mac{"/dev/nvme0n1p2",2048+200*MiB/512,140*GiB,FileSystem::Type::Apfs};
    Partition root{"/dev/nvme0n1p3",2048+(200*MiB+140*GiB)/512,93*GiB,FileSystem::Type::Ext4};
    PartitionPage* page;
    Fixture() {
        efi.flags=PartitionTable::Boot;
        disk.table.parts={&efi,&mac,&root}; core.model.devices={&disk};
        page=new PartitionPage(&core,config);
        page->resize(960,650); page->show(); page->activateWindow(); pump();
    }
    ~Fixture() { delete page; pump(); }
    void select(int row) {
        page->m_table->setCurrentItem(page->m_table->topLevelItem(row));
        require(page->m_edit->isEnabled(),"The chosen existing partition cannot be edited");
    }
    void editRoot(bool accept,bool keyboard=false) {
        select(2); page->m_edit->setFocus(); pump();
        QString error;
        QTimer::singleShot(0,page,[&] {
            auto* dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
            if(!dialog) { error="Edit dialog did not open"; return; }
            auto* consent=dialog->findChild<QCheckBox*>("coreFormatRootConsent");
            auto* buttons=dialog->findChild<QDialogButtonBox*>();
            if(!consent || !buttons) { error="Missing edit controls"; dialog->reject(); return; }
            if(buttons->button(QDialogButtonBox::Ok)->isEnabled()) error="Format lacks explicit consent";
            if(accept) {
                consent->setChecked(true);
                if(keyboard) {
                    buttons->button(QDialogButtonBox::Ok)->setFocus();
                    key(buttons->button(QDialogButtonBox::Ok),Qt::Key_Return);
                } else buttons->button(QDialogButtonBox::Ok)->click();
            } else buttons->button(QDialogButtonBox::Cancel)->click();
        });
        if(keyboard) key(page->m_edit,Qt::Key_Space);
        else page->m_edit->click();
        // The offscreen plugin has no window manager to reactivate the parent
        // when a modal closes. Activate it without choosing a focus widget.
        page->activateWindow(); pump();
        require(error.isEmpty(),qPrintable(error));
    }
    void preservedPlan() {
        require(!efi.format && efi.mount=="/boot/efi","EFI is not reused without formatting");
        require(!mac.format && mac.mount.isEmpty(),"The APFS partition was changed");
        require(root.format && root.mount=="/","Only the chosen root should be formatted");
        require(core.formats==1 && core.tableCreates==0,"Unexpected partition operation was queued");
        require(page->m_table->topLevelItem(0)->text(4)=="No" &&
                page->m_table->topLevelItem(1)->text(4)=="No" &&
                page->m_table->topLevelItem(2)->text(4)=="Yes","Format table contradicts the plan");
    }
};
// Cancel any modal synchronously opened by a key, without letting a failed
// regression hang the harness. This also exercises the real Erase warning.
static bool pressWithModalGuard(PartitionPage* page,Qt::Key value,bool checkErase=false) {
    bool opened=false; QString error;
    QTimer timer; timer.setSingleShot(true);
    QObject::connect(&timer,&QTimer::timeout,page,[&] {
        auto* dialog=qobject_cast<QDialog*>(QApplication::activeModalWidget());
        if(!dialog) return;
        opened=true;
        if(checkErase) {
            auto* box=qobject_cast<QMessageBox*>(dialog);
            if(!box || !box->text().contains("Remove every partition on /dev/nvme0n1"))
                error="Explicit Erase did not open its disk warning";
            else if(box->defaultButton()!=box->button(QMessageBox::Cancel))
                error="Erase warning no longer defaults to Cancel";
        }
        dialog->reject();
    });
    timer.start(0); key(QApplication::focusWidget(),value); pump();
    require(error.isEmpty(),qPrintable(error)); return opened;
}
int main(int argc,char** argv) {
    QApplication app(argc,argv); app.setQuitOnLastWindowClosed(false);
    int checks=0,failures=0;
    auto check=[&](const char* name,const std::function<void()>& test) {
        try { test(); ++checks; std::cout<<"PASS "<<name<<"\n"; }
        catch(const std::exception& error) { ++failures; std::cerr<<"FAIL "<<name<<": "<<error.what()<<"\n"; }
    };
    check("Accepted mouse edit preserves p3, focus and per-partition plan",[] {
        Fixture f; f.editRoot(true);
        const bool tableFocused=f.page->m_table->hasFocus();
        const bool selectedRoot=f.page->selection()==&f.root;
        const bool editEnabled=f.page->m_edit->isEnabled();
        require(!pressWithModalGuard(f.page,Qt::Key_Space),"Space after Edit opened a destructive modal");
        require(tableFocused,"Accepted Edit did not return focus to the table");
        require(selectedRoot,"Accepted Edit lost the selected partition");
        require(editEnabled,"Refresh disabled Edit for a surviving selection");
        require(!pressWithModalGuard(f.page,Qt::Key_Return),"Enter after Edit opened a modal");
        f.preservedPlan();
    });
    check("Keyboard Edit and Return consent leave safe table focus",[] {
        Fixture f; f.editRoot(true,true);
        require(f.page->m_table->hasFocus() && f.page->selection()==&f.root,"Keyboard edit lost safe selection/focus");
        require(!pressWithModalGuard(f.page,Qt::Key_Space),"Space after keyboard Edit opened a modal");
        f.preservedPlan();
    });
    check("Cancelled edit preserves selection and queues no jobs",[] {
        Fixture f; f.editRoot(false);
        require(f.page->selection()==&f.root,"Cancel lost the selection");
        require(!f.page->m_erase->hasFocus(),"Cancel moved focus to Erase");
        require(!f.root.format && !f.efi.format && !f.mac.format,"Cancel changed the format plan");
        require(f.core.formats==0 && f.core.tableCreates==0,"Cancel queued a partition job");
    });
    check("Accepted EFI reuse keeps p1 selected and safe focus without formatting",[] {
        Fixture f; f.select(0); f.page->m_edit->setFocus(); pump();
        QTimer::singleShot(0,f.page,[] {
            auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget());
            if(box) box->button(QMessageBox::Yes)->click();
        });
        f.page->m_edit->click(); f.page->activateWindow(); pump();
        require(f.page->selection()==&f.efi && f.page->m_table->hasFocus(),"EFI reuse lost safe selection/focus");
        require(f.efi.mount=="/boot/efi" && !f.efi.format,"EFI reuse would format the ESP");
        require(!pressWithModalGuard(f.page,Qt::Key_Space),"Space after EFI Edit opened a modal");
        require(f.core.formats==0 && f.core.tableCreates==0,"EFI reuse queued destructive jobs");
    });
    check("Cancelled EFI reuse preserves selection and queues no jobs",[] {
        Fixture f; f.select(0); f.page->m_edit->setFocus(); pump();
        QTimer::singleShot(0,f.page,[] {
            auto* box=qobject_cast<QMessageBox*>(QApplication::activeModalWidget());
            if(box) box->button(QMessageBox::No)->click();
        });
        f.page->m_edit->click(); f.page->activateWindow(); pump();
        require(f.page->selection()==&f.efi,"Cancelling EFI reuse lost the selection");
        require(!f.page->m_erase->hasFocus(),"Cancelling EFI reuse moved focus to Erase");
        require(f.efi.mount.isEmpty() && !f.efi.format,"Cancelling EFI reuse changed the ESP");
        require(f.core.formats==0 && f.core.tableCreates==0,"Cancelling EFI reuse queued jobs");
    });
    check("Refresh binds a replacement object with the same value identity",[] {
        Fixture f; f.select(2);
        Partition replacement{f.root.path,f.root.first,f.root.capacity(),FileSystem::Type::Ext4};
        f.disk.table.parts[2]=&replacement;
        f.page->refresh();
        require(f.page->selection()==&replacement,"Selection kept an old object or was lost after model replacement");
    });
    check("Changed boundaries and removed partitions invalidate selection",[] {
        Fixture f; f.select(2); ++f.root.first; f.page->refresh();
        require(!f.page->selection() && !f.page->m_edit->isEnabled(),"Changed boundary restored a stale selection");
        f.select(2); f.disk.table.parts.removeLast(); f.page->refresh();
        require(!f.page->selection() && !f.page->m_edit->isEnabled(),"Removed partition restored a stale selection");
    });
    check("Different device identity cannot inherit the old row choice",[] {
        Fixture f; f.select(2); f.disk.path="/dev/nvme1n1"; f.page->refresh();
        require(!f.page->selection() && !f.page->m_edit->isEnabled(),"A different disk inherited the selection");
    });
    check("Deliberate keyboard Erase is reachable and defaults to Cancel",[] {
        Fixture f; f.editRoot(true);
        for(int tries=0;tries<20 && !f.page->m_erase->hasFocus();++tries)
            key(QApplication::focusWidget(),Qt::Key_Tab);
        require(f.page->m_erase->hasFocus(),"Erase is no longer keyboard accessible");
        require(pressWithModalGuard(f.page,Qt::Key_Space,true),"Explicit keyboard Erase did not open a confirmation");
        require(f.core.tableCreates==0 && f.core.reverts==0,"Cancelling Erase changed the plan");
        f.preservedPlan();
    });
    std::cout<<"NATIVE PARTITION FOCUS "<<(failures?"FAILED ":"PASSED ")
             <<checks<<" cases; "<<failures<<" failures\n";
    return failures?1:0;
}
'''
    inputs = {str(path.relative_to(source)): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in (cpp_path, header_path)}
    if artifacts:
        artifacts.mkdir(parents=True, exist_ok=True)
        (artifacts / "probe.cpp").write_text(code)
        (artifacts / "inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
    if prepare_only:
        if not artifacts:
            raise RuntimeError("--prepare-only requires --artifacts.")
        (artifacts / "result.json").write_text(json.dumps({
            "status": "prepared_not_executed", "inputs_sha256": inputs,
            "probe_sha256": hashlib.sha256(code.encode()).hexdigest(),
        }, indent=2) + "\n")
        print("NATIVE PARTITION FOCUS PREPARED; NOT EXECUTED")
        return
    qt = next((name for name in ("Qt6Widgets", "Qt5Widgets")
               if subprocess.run(["pkg-config", "--exists", name]).returncode == 0), None)
    if qt is None:
        raise RuntimeError("Qt Widgets development files are required.")
    flags = shlex.split(subprocess.check_output(["pkg-config", "--cflags", "--libs", qt], text=True))
    flags += shlex.split(os.environ.get("LDFLAGS", ""))
    with tempfile.TemporaryDirectory(prefix="core-partition-focus-") as directory:
        work = Path(directory)
        (work / "probe.cpp").write_text(code)
        subprocess.run(["g++", "-std=c++17", "-fPIC", str(work / "probe.cpp"),
                        "-o", str(work / "probe"), *flags], check=True)
        result = subprocess.run([str(work / "probe")], text=True, capture_output=True,
                                timeout=30, env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
        print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="")
        if artifacts:
            (artifacts / "output.log").write_text(result.stdout + result.stderr)
            (artifacts / "result.json").write_text(json.dumps({
                "status": "passed" if result.returncode == 0 else "failed",
                "scope": "Shipping Advanced handlers with synthetic Qt disk models; no disk operations.",
                "qt": qt, "inputs_sha256": inputs,
                "probe_sha256": hashlib.sha256(code.encode()).hexdigest(),
                "exit_code": result.returncode,
            }, indent=2) + "\n")
        result.check_returncode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True,
                        help="Debian Calamares tree after the Vault source patch.")
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    run(args.source.resolve(), args.artifacts.resolve() if args.artifacts else None, args.prepare_only)
