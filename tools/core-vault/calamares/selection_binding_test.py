#!/usr/bin/python3
"""Exercise shipping native disk-selection handlers with synthetic Qt models.

The real patched ChoicePage handlers and PCM target-binding methods are compiled
unchanged. Only discovery/partition jobs and unrelated presentation widgets are
stubbed. No block device is opened and no privileged operation is available.
Run after patch_node.py, before building the native package.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

import base_patch


def function(text, signature, return_type):
    start, end, _ = base_patch.function_bounds(text, signature)
    return return_type + "\n" + text[start:end] + "\n"


def run(source, artifacts=None, prepare_only=False):
    choice_path = source / "src/modules/partition/gui/ChoicePage.cpp"
    core_path = source / "src/modules/partition/core/PartitionCoreModule.cpp"
    choice = choice_path.read_text()
    core = core_path.read_text()
    init = function(choice, "ChoicePage::init( PartitionCoreModule* core )", "void")
    if "qOverload<int>(&QComboBox::activated)" not in init or \
            "&QAbstractItemModel::modelReset" not in init or "currentIndexChanged" in init:
        raise RuntimeError("Drive selection must use explicit activation and path-based reset handling.")

    start = core.index("    // Automatic installation retains the visible choice independently")
    end = core.index("    QString mode=", start)
    target_header = core[start:end]
    pcm_methods = function(core,
        "PartitionCoreModule::installationDeviceIdentity(const QString& path) const",
        "QJsonObject")
    for signature, result in [
        ("PartitionCoreModule::clearAutomaticInstallTarget()", "void"),
        ("PartitionCoreModule::setAutomaticInstallTarget(const QString& path)", "bool"),
        ("PartitionCoreModule::hasAutomaticInstallTarget(const QString& path) const", "bool"),
    ]:
        pcm_methods += function(core, signature, result)

    choice_methods = function(choice,
        "setModelToComboBox( QComboBox* box, QAbstractItemModel* model )", "void")
    choice_methods += function(choice,
        "restoreDeviceChoiceByPath(PartitionCoreModule* core, QComboBox* combo, const QString& path)",
        "static void")
    for signature, result in [
        ("ChoicePage::init( PartitionCoreModule* core )", "void"),
        ("ChoicePage::selectedDevice()", "Device*"),
        ("ChoicePage::restoreSelectedDevice()", "void"),
        ("ChoicePage::applyDeviceChoice()", "void"),
        ("ChoicePage::continueApplyDeviceChoice()", "void"),
        ("ChoicePage::applyActionChoice( InstallChoice choice )", "void"),
        ("ChoicePage::onActionChanged()", "void"),
        ("ChoicePage::onLeave()", "void"),
        ("ChoicePage::calculateNextEnabled() const", "bool"),
        ("ChoicePage::updateNextEnabled()", "void"),
        ("ChoicePage::setLastSelectedDeviceIndex( int index )", "void"),
    ]:
        choice_methods += function(choice, signature, result)

    code = r'''
#include <QtWidgets>
#include <QJsonDocument>
#include <QJsonObject>
#include <iostream>
#include <stdexcept>
#include <map>
#include <functional>
struct SilentLog { template<class T> SilentLog& operator<<(const T&) { return *this; } };
#define cDebug() SilentLog()
static void require(bool ok,const char* message) {
    if(!ok) throw std::runtime_error(message);
}
class Config {
public:
    enum class InstallChoice { NoChoice, Erase, Manual, Replace, Alongside };
    InstallChoice choice=InstallChoice::NoChoice;
    InstallChoice installChoice() const { return choice; }
    void setInstallChoice(InstallChoice value) { choice=value; }
    static std::map<InstallChoice,QString> installChoiceNames() { return {}; }
    QString eraseFsType() const { return "ext4"; }
    QString luksFileSystemType() const { return "luks"; }
    int swapChoice() const { return 0; }
};
using InstallChoice=Config::InstallChoice;
struct Device {
    QString path;
    QString deviceNode() const { return path; }
};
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
    void reset(const QList<Device*>& next) {
        beginResetModel(); devices=next; endResetModel();
    }
};
static QMap<QString,QByteArray> coreOfflineDiskIdentity;
class PartitionCoreModule : public QObject {
    Q_OBJECT
public:
    DeviceModel model;
    DeviceModel* m_deviceModel=&model;
    QString m_bootLoaderInstallPath, m_coreAutomaticTarget;
    QJsonObject m_coreAutomaticIdentity;
    QStringList queuedTargets;
    int revertCount=0;
    bool resetDuringRevert=false;
    std::function<void()> duringRevert;
    DeviceModel* deviceModel() const { return m_deviceModel; }
    QList<void*> efiSystemPartitions() const { return {}; }
    bool isDirty() { return !queuedTargets.isEmpty(); }
    void revertAllDevices() {
        ++revertCount; queuedTargets.clear();
        if(resetDuringRevert) {
            if(duringRevert) duringRevert();
            else {
                const auto devices=model.devices;
                model.reset(devices);
            }
            Q_EMIT reverted();
        }
    }
    void revertDevice(Device* device) {
        ++revertCount;
        if(device) queuedTargets.removeAll(device->path);
    }
    void setBootLoaderInstallPath(const QString& path) { m_bootLoaderInstallPath=path; }
    QJsonObject installationDeviceIdentity(const QString&) const;
    void clearAutomaticInstallTarget();
    bool setAutomaticInstallTarget(const QString&);
    bool hasAutomaticInstallTarget(const QString&) const;
    QJsonObject targetHeader(const Config* config) const {
''' + target_header + r'''
        return QJsonObject{{"target",target},{"boot_target",m_bootLoaderInstallPath},
                           {"expected",original}};
    }
signals:
    void reverted();
};
namespace Calamares {
using GlobalStorage=QMap<QString,QVariant>;
class JobQueue {
public:
    static JobQueue* instance() { static JobQueue queue; return &queue; }
    GlobalStorage* globalStorage() { static GlobalStorage storage; return &storage; }
};
namespace String { QString obscure(const QString& value) { return value; } }
qint64 GiBtoBytes(double value) { return qint64(value*1024*1024*1024); }
constexpr auto checkBoxStateChangedSignal=&QCheckBox::stateChanged;
}
namespace PartUtils {
static bool efi=false;
bool isEfiSystem() { return efi; }
}
namespace PartitionActions {
namespace Choices {
struct AutoPartitionOptions {
    QString table,filesystem,luks,passphrase,efi;
    qint64 space;
    int swap;
};
}
void doAutopartition(PartitionCoreModule* core,Device* device,Choices::AutoPartitionOptions) {
    require(device!=nullptr,"Partition preview received no target");
    core->queuedTargets.append(device->path);
}
}
namespace FileSystem { QString typeForName(const QString& value) { return value; } }
class EncryptWidget : public QWidget {
    Q_OBJECT
public:
    enum class Encryption { Disabled, Confirmed, Unconfirmed };
    Encryption state() const { return Encryption::Disabled; }
    QString passphrase() const { return {}; }
    bool isEncryptionCheckboxChecked() const { return false; }
    void setFilesystem(const QString&) {}
signals:
    void stateChanged();
};
class ChoicePage : public QWidget {
public:
    Config* m_config;
    PartitionCoreModule* m_core=nullptr;
    QComboBox* m_drivesCombo=new QComboBox(this);
    QComboBox* m_bootloaderComboBox=nullptr;
    QComboBox* m_eraseFsTypesChoiceComboBox=nullptr;
    QComboBox* m_replaceFsTypesChoiceComboBox=nullptr;
    QTreeView* m_beforePartitionBarsView=new QTreeView(this);
    EncryptWidget* m_encryptWidget=new EncryptWidget;
    QCheckBox* m_reuseHomeCheckBox=new QCheckBox(this);
    QString m_coreSelectedDevicePath;
    int m_lastSelectedDeviceIndex=-1;
    bool m_isEfi=false,m_enableEncryptionWidget=false,m_nextEnabled=false;
    bool hidden=false;
    int choiceCallbacks=0;
    explicit ChoicePage(Config* config):m_config(config) {
        m_encryptWidget->setParent(this);
        m_beforePartitionBarsView->setModel(new QStandardItemModel(2,1,this));
        // Match the shipping constructor: Next is queried before init().
        m_nextEnabled=true;
        updateNextEnabled();
        require(!m_nextEnabled,"Construction before init enables Continue");
    }
    void init(PartitionCoreModule*);
    Device* selectedDevice();
    void restoreSelectedDevice();
    void applyDeviceChoice();
    void continueApplyDeviceChoice();
    void applyActionChoice(InstallChoice);
    void onActionChanged();
    void onLeave();
    bool calculateNextEnabled() const;
    void updateNextEnabled();
    void setLastSelectedDeviceIndex(int);
    bool isNextEnabled() const { return m_nextEnabled; }
    void nextStatusChanged(bool) {}
    void checkInstallChoiceRadioButton(InstallChoice) {}
    void setupChoices() {}
    void hideButtons() { hidden=true; }
    void setupActions() { hidden=false; }
    void updateDeviceStatePreview() {}
    void actionChosen() { ++choiceCallbacks; onActionChanged(); }
    void deviceChosen() {}
    void onEncryptWidgetStateChanged() {}
    void onHomeCheckBoxStateChanged() {}
    void onPartitionToReplaceSelected(const QModelIndex&,const QModelIndex&) {}
    void doAlongsideSetupSplitter(const QModelIndex&,const QModelIndex&) {}
    void updateActionChoicePreview(InstallChoice) {
        // Deliberately retain the old hidden selector's first-disk default.
        // The shipping handlers under test must never use it as an authority.
        delete m_bootloaderComboBox;
        m_bootloaderComboBox=new QComboBox(this);
        m_bootloaderComboBox->addItem("QA SMALL 119",QString("/dev/sda"));
        m_bootloaderComboBox->addItem("QA LARGE 931",QString("/dev/sdb"));
        m_bootloaderComboBox->hide();
    }
};
''' + pcm_methods + choice_methods + r'''
struct Fixture {
    Device small{"/dev/sda"},large{"/dev/sdb"},duplicate{"/dev/sdb"};
    Config config;
    PartitionCoreModule core;
    ChoicePage choice{&config};
    explicit Fixture(bool efi=false,bool onlyOne=false) {
        PartUtils::efi=efi;
        coreOfflineDiskIdentity.clear();
        for(auto* disk:{&small,&large}) {
            const QJsonObject id{{"name",disk->path},
                {"serial",disk==&small?"QA_SMALL119":"QA_LARGE931"},
                {"size",double(disk==&small?119:931)*1024*1024*1024}};
            coreOfflineDiskIdentity[disk->path]=QJsonDocument(id).toJson(QJsonDocument::Compact);
        }
        core.model.reset(onlyOne?QList<Device*>{&small}:QList<Device*>{&small,&large});
        choice.init(&core);
    }
    void select(int row) {
        choice.m_drivesCombo->setCurrentIndex(row);
        QMetaObject::invokeMethod(choice.m_drivesCombo,"activated",Qt::DirectConnection,Q_ARG(int,row));
    }
    void erase() { config.setInstallChoice(InstallChoice::Erase); choice.onActionChanged(); }
    void second() { select(1); erase(); }
    void bound(const QString& expected) {
        require(choice.calculateNextEnabled(),"Continue was not enabled for a valid choice");
        const auto plan=core.targetHeader(&config);
        require(plan.value("target").toString()==expected,"Plan target changed from the visible choice");
        require(plan.value("expected").toObject().value("name").toString()==expected,
                "The retained identity belongs to another disk");
        require(core.queuedTargets==QStringList{expected},"Queued operations target another disk");
        require(core.hasAutomaticInstallTarget(expected),"Explicit identity binding was lost");
    }
    void blocked() {
        require(config.installChoice()==InstallChoice::NoChoice,"Lost choice retains an installation method");
        require(!choice.calculateNextEnabled(),"Lost choice still allows Continue");
        require(core.m_coreAutomaticTarget.isEmpty() && core.m_coreAutomaticIdentity.isEmpty(),
                "Lost choice retains an automatic identity");
        require(core.m_bootLoaderInstallPath.isEmpty(),"Lost choice retains a boot target");
    }
};
static int checks=0;
template<class Function> void check(const char* name,Function body) {
    body(); ++checks; std::cout<<"PASS "<<name<<"\n";
}
int main(int argc,char** argv) {
    QApplication app(argc,argv);
    try {
        check("Construction before core initialization fails closed",[] {
            Config config; ChoicePage choice(&config);
            require(!choice.calculateNextEnabled(),"Uninitialized core enables Continue");
            PartitionCoreModule core; choice.m_core=&core; core.m_deviceModel=nullptr;
            require(!choice.calculateNextEnabled(),"Missing device model enables Continue");
        });
        for(bool efi:{false,true}) {
            check(efi?"UEFI second disk through Continue":"BIOS second disk through Continue",[efi] {
                Fixture f(efi); f.second(); f.bound("/dev/sdb");
                require(f.choice.m_bootloaderComboBox->currentData().toString()=="/dev/sda",
                        "Regression fixture no longer has a first-disk hidden default");
                f.choice.onLeave(); f.bound("/dev/sdb");
                require(f.core.m_bootLoaderInstallPath=="/dev/sdb","Continue read the hidden first disk");
                f.core.setBootLoaderInstallPath("/dev/sda");
                require(f.core.targetHeader(&f.config).value("target").toString()=="/dev/sdb",
                        "Changing the boot path silently retargeted the plan");
                f.choice.onLeave();
                require(f.core.m_bootLoaderInstallPath=="/dev/sdb","Repeated Continue lost the selected disk");
            });
            check(efi?"UEFI first disk remains supported":"BIOS first disk remains supported",[efi] {
                Fixture f(efi); f.select(0); f.erase(); f.choice.onLeave(); f.bound("/dev/sda");
            });
            check(efi?"UEFI initial one-disk choice remains usable":"BIOS initial one-disk choice remains usable",[efi] {
                Fixture f(efi,true); f.erase(); f.choice.onLeave(); f.bound("/dev/sda");
            });
        }
        check("Back before a method preserves the initial one-disk choice",[] {
            Fixture f(false,true);
            f.choice.onLeave();
            require(f.choice.selectedDevice()==&f.small && f.choice.m_coreSelectedDevicePath=="/dev/sda",
                    "Back discarded the initial valid drive");
            require(f.config.installChoice()==InstallChoice::NoChoice && !f.choice.calculateNextEnabled(),
                    "Backward navigation authorized an installation method");
            f.erase(); f.choice.onLeave(); f.bound("/dev/sda");
        });
        check("Back before a method preserves an explicitly selected second disk",[] {
            Fixture f; f.select(1); f.choice.onLeave();
            require(f.choice.selectedDevice()==&f.large && f.choice.m_coreSelectedDevicePath=="/dev/sdb",
                    "Back discarded the explicitly selected second drive");
            require(f.config.installChoice()==InstallChoice::NoChoice && f.core.queuedTargets.isEmpty(),
                    "Backward navigation queued an automatic erase");
            f.erase(); f.choice.onLeave(); f.bound("/dev/sdb");
        });
        check("Model reordering restores the path without requeueing",[] {
            Fixture f; f.second(); const int callbacks=f.choice.choiceCallbacks;
            f.core.model.reset({&f.large,&f.small}); QApplication::processEvents();
            require(f.choice.m_drivesCombo->currentIndex()==0,"Second disk was not restored at its new row");
            require(f.choice.selectedDevice()==&f.large,"Row zero replaced the selected path");
            require(f.choice.choiceCallbacks==callbacks,"A reset was treated as a user choice");
            f.choice.onLeave(); f.bound("/dev/sdb");
        });
        check("Removed selection stays invalid after the disk reappears",[] {
            Fixture f; f.second(); f.core.model.reset({&f.small}); f.blocked();
            require(f.choice.m_drivesCombo->currentIndex()==-1,"Missing disk fell back to the first row");
            f.core.model.reset({&f.small,&f.large}); f.blocked();
            require(f.choice.m_drivesCombo->currentIndex()==-1,"A later reset silently revived a lost choice");
            f.select(1); f.erase(); f.choice.onLeave(); f.bound("/dev/sdb");
        });
        check("Changed identity invalidates selection",[] {
            Fixture f; f.second();
            coreOfflineDiskIdentity["/dev/sdb"]=QJsonDocument(QJsonObject{
                {"name","/dev/sdb"},{"serial","REPLACEMENT"},{"size",double(931)*1024*1024*1024}}).toJson();
            f.core.model.reset({&f.small,&f.large}); f.blocked();
        });
        check("Missing identity blocks automatic preview",[] {
            Fixture f; f.select(1); coreOfflineDiskIdentity.remove("/dev/sdb"); f.erase(); f.blocked();
            require(f.core.queuedTargets.isEmpty(),"Missing identity queued partition operations");
        });
        check("Duplicate device paths cannot bind",[] {
            Fixture f; f.core.model.reset({&f.small,&f.large,&f.duplicate}); f.select(1); f.blocked();
            // The selection itself is rejected and methods are hidden; there
            // is no Erase button action to invoke after this point.
            require(f.choice.hidden,"Duplicate selection still exposes installation methods");
            require(!f.core.setAutomaticInstallTarget("/dev/sdb"),"Duplicate identity could still bind");
            require(f.core.queuedTargets.isEmpty(),"Duplicate identity queued partition operations");
        });
        check("Programmatic row changes do not authorize a new target",[] {
            Fixture f; f.second(); f.choice.m_drivesCombo->setCurrentIndex(0);
            require(!f.choice.calculateNextEnabled(),"Unactivated row change enables Continue");
            require(f.core.m_coreAutomaticTarget=="/dev/sdb","Unactivated row change rebound the target");
            f.choice.onLeave(); f.blocked();
        });
        check("Method click cannot approve a programmatic row fallback",[] {
            Fixture f; f.second(); f.choice.m_drivesCombo->setCurrentIndex(0); f.erase(); f.blocked();
            require(!f.core.queuedTargets.contains("/dev/sda"),"Method click queued the unchosen first disk");
        });
        check("Explicitly switching drives replaces the old preview",[] {
            Fixture f; f.second(); f.select(0); f.erase(); f.choice.onLeave(); f.bound("/dev/sda");
            f.select(1); f.erase(); f.choice.onLeave(); f.bound("/dev/sdb");
        });
        check("Explicit switch survives synchronous model-reset and reverted callbacks",[] {
            Fixture f; f.second(); f.core.resetDuringRevert=true;
            f.select(0);
            require(f.choice.selectedDevice()==&f.small && f.choice.m_coreSelectedDevicePath=="/dev/sda",
                    "Revert callback cleared the explicitly selected new path");
            f.erase(); f.choice.onLeave(); f.bound("/dev/sda");
            f.select(1); f.erase(); f.choice.onLeave(); f.bound("/dev/sdb");
        });
        check("Removed explicit target during revert cannot be restored by row",[] {
            Fixture f; f.second(); f.core.resetDuringRevert=true;
            f.core.duringRevert=[&f] { f.core.model.reset({&f.large}); };
            f.select(0); f.blocked();
            require(f.choice.m_drivesCombo->currentIndex()==-1,"Removed explicit target fell back to a disk");
        });
        check("Replaced explicit identity during revert cannot be rebound by path",[] {
            Fixture f; f.second(); f.core.resetDuringRevert=true;
            f.core.duringRevert=[&f] {
                coreOfflineDiskIdentity["/dev/sda"]=QJsonDocument(QJsonObject{
                    {"name","/dev/sda"},{"serial","REPLACED_DURING_REVERT"},{"size",double(119)*1024*1024*1024}}).toJson();
                f.core.model.reset({&f.small,&f.large});
            };
            f.select(0); f.blocked();
            require(f.choice.m_drivesCombo->currentIndex()==-1,"Replacement silently revived an explicit path");
        });
        check("Disappeared and reappeared target stays invalid until another activation",[] {
            Fixture f; f.second(); f.core.resetDuringRevert=true;
            f.core.duringRevert=[&f] {
                f.core.model.reset({&f.large});
                f.core.model.reset({&f.small,&f.large});
            };
            f.select(0); f.blocked();
            require(f.choice.m_drivesCombo->currentIndex()==-1,"A restored path revived a genuinely lost choice");
            f.core.resetDuringRevert=false;
            f.select(0); f.erase(); f.choice.onLeave(); f.bound("/dev/sda");
        });
        check("Missing visible selection fails closed on Continue",[] {
            Fixture f; f.second(); f.choice.m_drivesCombo->setCurrentIndex(-1); f.choice.onLeave(); f.blocked();
        });
        check("Advanced keeps its independently selected root and boot disk",[] {
            Fixture f; f.select(1); f.config.setInstallChoice(InstallChoice::Manual);
            f.core.clearAutomaticInstallTarget(); f.core.setBootLoaderInstallPath("/dev/sdb");
            f.core.queuedTargets=QStringList{"/dev/sdb"}; f.choice.onLeave();
            require(f.config.installChoice()==InstallChoice::Manual,"Advanced mode was changed");
            require(f.core.m_bootLoaderInstallPath=="/dev/sdb" && f.core.queuedTargets==QStringList{"/dev/sdb"},
                    "ChoicePage changed the Advanced target or operations");
        });
        check("Explicit Advanced handoff preserves manual choice",[] {
            Fixture f; f.config.setInstallChoice(InstallChoice::Manual);
            f.choice.setLastSelectedDeviceIndex(1);
            require(f.choice.selectedDevice()==&f.large && f.choice.m_coreSelectedDevicePath=="/dev/sdb",
                    "Advanced handoff lost its selected disk");
            require(f.config.installChoice()==InstallChoice::Manual && f.core.queuedTargets.isEmpty(),
                    "Advanced handoff queued an automatic erase");
        });
        std::cout<<"NATIVE SELECTION BINDING PASSED "<<checks<<" cases\n";
        return 0;
    } catch(const std::exception& error) {
        std::cerr<<"FAIL "<<error.what()<<"\n"; return 1;
    }
}
#include "probe.moc"
'''
    inputs = {
        str(path.relative_to(source)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (choice_path, core_path,
                     source / "src/modules/partition/gui/ChoicePage.h",
                     source / "src/modules/partition/core/PartitionCoreModule.h")
    }
    if artifacts:
        artifacts.mkdir(parents=True, exist_ok=True)
        (artifacts / "probe.cpp").write_text(code)
        (artifacts / "inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
    if prepare_only:
        if not artifacts:
            raise RuntimeError("--prepare-only requires --artifacts.")
        (artifacts / "result.json").write_text(json.dumps({
            "status": "prepared_not_executed",
            "scope": "Shipping native source fragments extracted; the Qt regression has not run.",
            "inputs_sha256": inputs,
            "probe_sha256": hashlib.sha256(code.encode()).hexdigest(),
        }, indent=2) + "\n")
        print("NATIVE SELECTION BINDING PREPARED; NOT EXECUTED")
        return
    qt = next((name for name in ("Qt6Widgets", "Qt5Widgets")
               if subprocess.run(["pkg-config", "--exists", name]).returncode == 0), None)
    if qt is None:
        raise RuntimeError("Qt Widgets development files are required.")
    flags = shlex.split(subprocess.check_output(
        ["pkg-config", "--cflags", "--libs", qt], text=True))
    moc_candidates = (["/usr/lib/qt6/libexec/moc", shutil.which("moc6")]
                      if qt == "Qt6Widgets" else
                      ["/usr/lib/qt5/bin/moc", shutil.which("moc")])
    moc = next((str(path) for path in moc_candidates if path and Path(path).is_file()), None)
    if not moc:
        raise RuntimeError("The matching Qt moc tool is required.")
    with tempfile.TemporaryDirectory(prefix="core-selection-binding-") as directory:
        work = Path(directory)
        (work / "probe.cpp").write_text(code)
        subprocess.run([moc, str(work / "probe.cpp"), "-o", str(work / "probe.moc")], check=True)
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
                "scope": "Shipping native handlers with synthetic Qt device models; no disk operations.",
                "qt": qt, "inputs_sha256": inputs,
                "probe_sha256": hashlib.sha256(code.encode()).hexdigest(),
                "exit_code": result.returncode,
            }, indent=2) + "\n")
        result.check_returncode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True,
                        help="Debian Calamares tree after the Node source patch.")
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--prepare-only", action="store_true",
                        help="Retain the source-derived probe without compiling or executing it.")
    args = parser.parse_args()
    run(args.source.resolve(), args.artifacts.resolve() if args.artifacts else None, args.prepare_only)
