
// CORE_PARTITION_PLAN_V1: serialize the real mutable model and actual queued jobs.
QJsonObject
PartitionCoreModule::installPlan(const Config* config) const
{
    // Automatic installation retains the visible choice independently of the
    // bootloader model. A changed boot path must fail validation, not retarget
    // both fields together. Advanced remains bound to its selected root disk.
    const bool automatic=config->installChoice()==Config::InstallChoice::Erase;
    const QString target=automatic?m_coreAutomaticTarget:m_bootLoaderInstallPath;
    const auto original=automatic?m_coreAutomaticIdentity:
        QJsonDocument::fromJson(coreOfflineDiskIdentity.value(target)).object();
    QString mode=config->installChoice()==Config::InstallChoice::Erase?QStringLiteral("erase"):QStringLiteral("advanced");
    if(mode==QStringLiteral("advanced") && QCoreApplication::instance()->property("coreInstallEraseDisk").toString()==target) mode=QStringLiteral("erase-layout");
    QJsonArray disks;
    for(const auto* info:m_deviceInfos) {
        auto* d=info->device.data(); QJsonArray parts,operations;
        const auto prior=QJsonDocument::fromJson(coreOfflineDiskIdentity.value(d->deviceNode())).object();
        if(d->partitionTable()) for(auto it=PartitionIterator::begin(d);it!=PartitionIterator::end(d);++it) {
            auto* p=*it; if(isPartitionFreeSpace(p)) continue;
            QString oldPath,partUuid=p->uuid(),filesystem=FileSystem::nameForType(p->fileSystem().type()).toLower();
            for(const auto& old:prior.value("partitions").toArray()) {
                const auto initial=old.toObject();
                if(initial.value("first").toDouble()==double(p->firstSector()*d->logicalSize()) && initial.value("size").toDouble()==double(p->capacity())) {
                    oldPath=initial.value("path").toString();
                    if(partUuid.isEmpty()) partUuid=initial.value("partuuid").toString();
                    // A preserved partition may use a filesystem KPM cannot name.
                    // Its independently probed signature is authoritative; no job
                    // or mount may target this partition under the guard policy.
                    if(!isPartitionNew(p) && !PartitionInfo::format(p)) filesystem=initial.value("fs").toString();
                }
            }
            parts.append(QJsonObject{
                {"path",p->partitionPath()},{"device",p->devicePath()},{"first",double(p->firstSector()*d->logicalSize())},{"size",double(p->capacity())},
                {"fs",filesystem},{"label",p->label()},{"original_path",oldPath},{"efi",d->partitionTable()->type()==PartitionTable::gpt && PartUtils::isEfiBootable(p)},
                {"bios_grub",PartitionInfo::flags(p).testFlag(KPM_PARTITION_FLAG(BiosGrub))},
                {"extended",p->roles().has(PartitionRole::Extended)},{"logical",p->roles().has(PartitionRole::Logical)},
                {"uuid",partUuid},{"mount",PartitionInfo::mountPoint(p)},
                {"format",PartitionInfo::format(p)},{"new",isPartitionNew(p)}});
        }
        for(const auto& job:info->jobs()) {
            QJsonObject operation{{"type",QString::fromLatin1(job->metaObject()->className())}};
            Device* operationDevice=nullptr;
            if(auto* j=qobject_cast<CreatePartitionTableJob*>(job.data())) operationDevice=j->device();
            else if(auto* j=qobject_cast<CreatePartitionJob*>(job.data())) operationDevice=j->device();
            else if(auto* j=qobject_cast<DeletePartitionJob*>(job.data())) operationDevice=j->device();
            else if(auto* j=qobject_cast<FormatPartitionJob*>(job.data())) operationDevice=j->device();
            else if(auto* j=qobject_cast<SetPartFlagsJob*>(job.data())) operationDevice=j->device();
            else if(auto* j=qobject_cast<ChangeFilesystemLabelJob*>(job.data())) operationDevice=j->device();
            operation.insert("device",operationDevice?operationDevice->deviceNode():QString());
            if(auto* pj=qobject_cast<PartitionJob*>(job.data())) {
                auto* p=pj->partition();
                operation.insert("partition_device",p->devicePath());
                operation.insert("first",double(p->firstSector()*d->logicalSize()));
                operation.insert("size",double(p->capacity()));operation.insert("path",p->partitionPath());
            }
            operations.append(operation);
        }
        disks.append(QJsonObject{{"path",d->deviceNode()},{"name",d->name()},
            {"logical_size",double(d->logicalSize())},{"table_before",prior.value("pttype").toString().isEmpty()?QStringLiteral("none"):prior.value("pttype").toString()},
            {"table_after",!d->partitionTable()?QStringLiteral("none"):d->partitionTable()->type()==PartitionTable::gpt?QStringLiteral("gpt"):KPMHelpers::isMSDOSPartition(d->partitionTable()->type())?QStringLiteral("dos"):QStringLiteral("other")},
            {"partitions",parts},{"jobs",operations}});
    }
    return QJsonObject{{"schema",1},{"product",QStringLiteral("CORE_PRODUCT_KEY")},{"mode",mode},
        {"firmware",PartUtils::isEfiSystem()?QStringLiteral("efi"):QStringLiteral("bios")},
        {"target",target},{"boot_target",m_bootLoaderInstallPath},{"expected",original},{"disks",disks}};
}
QString
PartitionCoreModule::validateInstallPlan(const Config* config) const
{
    return coreOfflineValidate(installPlan(config));
}

// CORE_AUTOMATIC_TARGET_V1: resolve a unique eligible device by path, never row.
QJsonObject
PartitionCoreModule::installationDeviceIdentity(const QString& path) const
{
    auto* model=m_deviceModel;
    if (!model || path.isEmpty()) return {};
    int matches=0;
    for (int row=0; row<model->rowCount(); ++row) {
        auto* device=model->deviceForIndex(model->index(row,0));
        if (device && device->deviceNode()==path) ++matches;
    }
    if (matches!=1) return {};
    const auto identity=QJsonDocument::fromJson(coreOfflineDiskIdentity.value(path)).object();
    return identity.value(QStringLiteral("name")).toString()==path?identity:QJsonObject{};
}

void
PartitionCoreModule::clearAutomaticInstallTarget()
{
    m_coreAutomaticTarget.clear();
    m_coreAutomaticIdentity=QJsonObject{};
}

bool
PartitionCoreModule::setAutomaticInstallTarget(const QString& path)
{
    const auto identity=installationDeviceIdentity(path);
    clearAutomaticInstallTarget();
    setBootLoaderInstallPath(QString());
    if (identity.isEmpty()) return false;
    m_coreAutomaticTarget=path;
    m_coreAutomaticIdentity=identity;
    setBootLoaderInstallPath(path);
    return true;
}

bool
PartitionCoreModule::hasAutomaticInstallTarget(const QString& path) const
{
    if (path.isEmpty() || path!=m_coreAutomaticTarget || m_coreAutomaticIdentity.isEmpty())
        return false;
    return installationDeviceIdentity(path)==m_coreAutomaticIdentity;
}
