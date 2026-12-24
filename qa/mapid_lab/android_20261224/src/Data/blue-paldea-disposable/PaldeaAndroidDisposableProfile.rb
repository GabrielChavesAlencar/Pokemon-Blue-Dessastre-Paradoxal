# Candidate only. Called after core Paldea binds but before title on a fresh QA copy.
module PaldeaAndroidDisposableProfile
  ROOT="Data/blue-paldea-disposable/".freeze
  NATIVE="Data/blue-paldea-opening/".freeze
  BANK="Data/blue-paldea-campaign-android/".freeze
  TEAL="Data/blue-paldea-kitakami-android/".freeze
  HEX=/\A[a-f0-9]{64}\z/
  KITAKAMI=[8063,8064,8065,8066,8069,8073,8074,8075,8076,8078,8080].freeze
  CORE=[8006,8007,8018,8034,8058].freeze
  BLUEBERRY="Data/blue-paldea-blueberry-android/".freeze
  BB_IDS=[8081,8083,8086,8088,8089,8090].freeze
  BB_ORDER=%w[MapIDBlueberry MapIDBlueberryFirstRoster MapIDCoastal
    PaldeaAndroidBlueberryLeagueMedia PaldeaAndroidBlueberryAdmission].freeze
  SCRIPT_NAMES=%w[MapIDKitakamiIntro MapIDKitakamiSigns MapIDKitakamiFestival
    MapIDKitakamiThirdCrystal MapIDKitakamiFinale PaldeaKitakamiFinaleOverlay PaldeaKitakamiAcademy].freeze

  def self.assert_copy!(root,marker)
    raise "Not a Paldea disposable root" unless /\A\/storage\/emulated\/0\/Download\/BlueMapID-Paldea-OFFLINE-QA-[a-z0-9]{12}\z/.match?(root) && !File.symlink?(root) &&
      File.realpath(Dir.pwd)==File.realpath(root) &&
      File.identical?("Data/Scripts.rxdata",File.join(root,"Data/Scripts.rxdata")) &&
      File.file?(ROOT+"copy.marker") && !File.symlink?(ROOT+"copy.marker") &&
      File.binread(ROOT+"copy.marker")==marker
    leaf=File.join(root,"UserData")
    raise "Unisolated Paldea test save" unless File.directory?(leaf) && !File.symlink?(leaf) &&
      File.identical?(System.data_directory,leaf) && File.identical?(SaveData::SAVE_DIR,leaf)
    slots=[SaveData::FILE_PATH,SaveData.get_backup_file_path,SaveData.get_full_path(SaveData::OLD_SAVE_SLOT)]
    SaveData.each_slot{|slot| slots << SaveData.get_full_path(slot)}
    raise "A save path escaped the copy" unless slots.all?{|p| File.identical?(File.dirname(p),leaf) && !File.symlink?(p)}
    receipt=ROOT+"initialized.marker"
    if File.exist?(receipt) || File.symlink?(receipt)
      raise "Invalid disposable launch receipt" unless File.file?(receipt) && !File.symlink?(receipt) &&
        File.binread(receipt)==marker
    else
      # JoiPlay creates these two runtime-private folders before Ruby starts.
      allowed=Dir.children(leaf).all? do |name|
        path=File.join(leaf,name)
        ["Temp","AppData"].include?(name) && File.directory?(path) && !File.symlink?(path)
      end
      raise "The first QA launch requires no saved slots" unless allowed &&
        slots.none?{|p| File.exist?(p) || File.symlink?(p)}
    end
    true
  end

  def self.verify!(file,sha,crypto,max=2_000_000)
    raise "Missing Paldea QA seal" unless HEX.match?(sha.to_s) && crypto.respond_to?(:sha256) &&
      file.is_a?(String) && !file.start_with?("/") && !file.include?("\\") &&
      file.split("/").all?{|s| !s.empty? && s!="." && s!=".."}
    prefix=""
    file.split("/").each do |part|
      prefix=prefix.empty? ? part : prefix+"/"+part
      raise "Linked Paldea QA asset" if File.symlink?(prefix)
    end
    raise "Missing Paldea QA file #{file}" unless File.file?(file) && File.size(file).between?(1,max)
    bytes=File.binread(file)
    raise "Changed Paldea QA file #{file}" unless crypto.sha256(bytes)==sha
    bytes
  end

  def self.qa_refusal!(line)
    File.binwrite(ROOT+"qa-refusal-direct.txt","Profile refused at line #{line}"+10.chr)
    false
  end
  def self.bind!(root:,marker:,plan_pin:,crypto:)
    return false if @attempted || !defined?(JSON)
    assert_copy!(root,marker)
    raw=verify!(ROOT+"Profile.json",plan_pin,crypto)
    plan=JSON.parse(raw)
    return qa_refusal!(__LINE__) unless plan["status"]=="PALDEA_DISPOSABLE_PROFILE_NOT_RUN" &&
      defined?(BluePocoPaldeaEntries) && BluePocoPaldeaEntries.ready? &&
      CORE.all?{|id| BluePocoPaldeaNative.active?(id)}
    pins=plan.fetch("sha256")
    native_raw=verify!(NATIVE+"Pins.txt",plan.fetch("native_pinset"),crypto,100_000)
    native=native_raw.lines.to_h{|ln| ln.chomp.split("=",2)}
    return qa_refusal!(__LINE__) unless native.size==473
    verify!(NATIVE+"KofuDetachedActivation.rb",native.fetch(NATIVE+"KofuDetachedActivation.rb"),crypto)
    bank_raw=verify!(ROOT+"PrivateMapBank.json",pins.fetch(ROOT+"PrivateMapBank.json"),crypto)
    bank=JSON.parse(bank_raw)
    roles=bank.fetch("maps")
    return qa_refusal!(__LINE__) unless plan.fetch("kitakami_ids")==KITAKAMI
    needed=KITAKAMI.flat_map do |id|
      r=roles.fetch(id.to_s)
      r.values_at("map","role","info")+r.fetch("media")
    end
    ruby_files=SCRIPT_NAMES.map{|n| TEAL+n+".rb.DISABLED"}+[BANK+"PrivateCampaignPort.rb.DISABLED"]
    finale=TEAL+"Finale.json"
    event_list=JSON.parse(verify!(finale,pins.fetch(finale),crypto)).fetch("events")
    needed+=event_list.map{|r| TEAL+File.basename(r.fetch("asset"))}
    bb=plan["blueberry"]
    return qa_refusal!(__LINE__) unless bb.is_a?(Hash) && bb.fetch("staged_ids")==BB_IDS
    optional_maps=[]
    if bb.fetch("enabled")==true
      # A supplied file or a template is never enough. Both the separately
      # certified receipt and the explicit switch are pinned in this plan.
      secure=ROOT+"BlueberryOriginalAudio.json"
      media=verify!(secure,bb.fetch("original_audio_receipt_sha256"),crypto)
      admission=verify!(BLUEBERRY+"Admission.json",pins.fetch(BLUEBERRY+"Admission.json"),crypto)
      optional_maps=BB_IDS
      optional_maps.each do |id|
        r=roles.fetch(id.to_s)
        needed.concat(r.values_at("map","role","info")+r.fetch("media"))
      end
      needed.concat(bb.fetch("files"))
    end
    needed += [TEAL+"AcademyEvent14.rxdata"] + plan.fetch("kitakami_actor_assets")
    (needed+ruby_files).uniq.each{|file| verify!(file,pins.fetch(file),crypto)}
    @attempted=true
    verify!("Data/blue-paldea-integrated-qa/Cohort.rb","9a200bd6eed89c814a10d10835f17ff144781257e757a0c9c57b22cd2919b73c",crypto)
    load "Data/blue-paldea-integrated-qa/Cohort.rb"
    kofu_trace=TracePoint.new(:return,:raise) do |t|
      if t.path.start_with?("Data/blue-paldea-opening/") &&
         (t.event==:raise || ([:activate!,:mount!,:install!].include?(t.method_id) && t.return_value == false))
        File.open(ROOT+"qa-refusal.txt","ab") do |f|
          f.puts("#{t.event} #{File.basename(t.path)}:#{t.lineno} #{t.method_id}" +
                 (t.event==:raise ? " #{t.raised_exception.class}: #{t.raised_exception.message}" : ""))
        end
      end
    end
    kofu_ok=kofu_trace.enable { PaldeaKofuDetachedActivation.activate!(crypto:crypto,pins:native,approved_copy:true) }
    return qa_refusal!(__LINE__) unless kofu_ok
    ruby_files.each{|file| load file}
    if defined?(PaldeaQAPinnedJson) && JSON.equal?(PaldeaQAPinnedJson)
      [PaldeaKitakamiFinaleOverlay,PaldeaAndroidPrivateCampaign].each do |owner|
        owner.const_set(:JSON,PaldeaQAPinnedJson) unless owner.const_defined?(:JSON,false)
      end
    end

    unless optional_maps.empty?
      BB_ORDER.each { |n| load BLUEBERRY+n+".rb.DISABLED" }
      return qa_refusal!(__LINE__) unless PaldeaAndroidBlueberryAdmission.prepare!(
        admission,plan_sha:pins.fetch(BLUEBERRY+"Admission.json"),verified_media:media,
        media_sha:bb.fetch("original_audio_receipt_sha256"),crypto:crypto,approved_copy:true)
    end
    academy=bank.fetch("kitakami")
    return qa_refusal!(__LINE__) unless PaldeaKitakamiAcademy.prepare!(cfg:academy,crypto:crypto,approved_copy:true)
    original=KITAKAMI.to_h{|id| file=roles.fetch(id.to_s).fetch("map"); [id.to_s,pins.fetch(file)]}
    overlay=PaldeaKitakamiFinaleOverlay.new_reader(
      plan:verify!(finale,pins.fetch(finale),crypto),sha:pins.fetch(finale),crypto:crypto,approved_copy:true,
      original_pins:original,read_verified_event: ->(name,digest) {
        actual=TEAL+File.basename(name)
        verify!(actual,digest,crypto,32_000)
        load_data(actual)
      })
    return qa_refusal!(__LINE__) unless overlay
    return qa_refusal!(__LINE__) unless PaldeaAndroidPrivateCampaign.activate!(bank_raw,
      manifest_sha:pins.fetch(ROOT+"PrivateMapBank.json"),crypto:crypto,approved_copy:true,cohort:KITAKAMI+optional_maps,
      kitakami_finale:overlay,ready_to_enter: ->(id) { (KITAKAMI.include?(id) || optional_maps.include?(id)) && roles.key?(id.to_s) })
    return qa_refusal!(__LINE__) unless PaldeaKitakamiAcademy.bind!
    return qa_refusal!(__LINE__) unless optional_maps.empty? || PaldeaAndroidBlueberryAdmission.bind!
    receipt=ROOT+"initialized.marker"
    unless File.exist?(receipt)
      File.open(receipt,File::WRONLY|File::CREAT|File::EXCL,0o600){|f| f.write(marker) }
    end
    true
  end
end
