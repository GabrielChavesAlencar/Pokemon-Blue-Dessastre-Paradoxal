# Hosted Windows boot for the signed Galar candidate only. Load this module
# from the scratch executable's reviewed hook, never from a distributed game.
module BlueGalarWindowsOpening
  MAX_ASSET=16*1024*1024
  START=[7021,7,7].freeze
  PEERS=[7023,7038,7099].freeze
  WORLDFILES=%w[Runtime/GalarOpeningBootHost.rb Runtime/opening-manifest-with-rail.json
    Runtime/opening-receipt-with-rail.json].freeze

  def self.boot!(game:,profile:,nonce:,edition:,world_pin:,activation_pin:,bridge_pin:,motostoke_plan_pin:nil,route2_wild_pin:nil,first_mine_pin:nil,first_mine_loader_pin:nil)
    return false if @attempted
    base=verified_dir(game)
    context=verified_dir(profile)
    runner=verified_dir(ENV["RUNNER_TEMP"])
    expanded=!motostoke_plan_pin.nil?
    mine_mode=!first_mine_pin.nil?
    return false if mine_mode&&(!expanded||route2_wild_pin.nil? || first_mine_loader_pin.nil?)
    return false if !mine_mode&&first_mine_loader_pin
    count=mine_mode ? 22 : expanded ? 18 : 12
    expected_mode=mine_mode ? "g03_mine_exact_bundle" : expanded ? "g02_motostoke_exact_bundle" : "g02_exact_bundle"
    guard=-> {
      ENV["GITHUB_ACTIONS"]=="true"&&ENV["RUNNER_OS"]=="Windows"&&
        [base,context,runner].all? && !base.casecmp?(context)&&under?(runner,base)&&under?(runner,context)&&
        File.realpath(Dir.pwd).casecmp?(base)&&File.file?(File.join(base,"Game.exe"))&&
        %w[APPDATA LOCALAPPDATA USERPROFILE HOME].zip(%w[appdata local home home]).all?{|key,leaf|
          actual=verified_dir(ENV[key]); expected=verified_dir(File.join(context,leaf))
          actual&&expected&&under?(context,expected)&&actual.casecmp?(expected)
        }&&
        defined?(SaveData::SAVE_DIR)&&verified_dir(SaveData::SAVE_DIR.to_s)==verified_dir(File.join(context,"saves"))&&
        File.directory?(File.join(context,"saves"))&&
        nonce.is_a?(String)&&nonce.match?(/\A[0-9a-f]{24}\z/)&&nonce==ENV["BLUE_GALAR_L_NONCE"]&&
        verified_dir(ENV["BLUE_GALAR_L_PROFILE"])==context&&ENV["BLUE_GALAR_L_MODE"]==expected_mode&&
        !File.exist?(File.join(base,"Data","blue-compile-request.txt"))&&
        !File.exist?(File.join(base,"Data","blue-galar-opening-qa-ready.txt"))
    }
    return false unless guard.call&&[:sword,:shield].include?(edition)&&
      [world_pin,activation_pin,bridge_pin].all?{|v|hex?(v)}&&defined?(BlueGalarRailEngineEnvelope)&&
      defined?(BlueRegionStart)&&defined?(Game)&&defined?(GameData)&&defined?(BlueJourney::WildTeams)&&
      defined?(BlueCampaign::Teams)&&defined?(BlueCampaign::TrainerMoney)&&
      defined?(Battle)&&defined?(NPCTrainer)
    # Compile the pinned Journey and Campaign before running this hook; do
    # not eval them twice or patch a different game's Battle classes.
    journey_ready=-> {guard.call&&Battle.ancestors.include?(BlueCampaign::Teams)&&
      NPCTrainer.ancestors.include?(BlueCampaign::TrainerMoney)&&Battle.ancestors.include?(BlueJourney::WildTeams)}
    return false unless journey_ready.call
    raw=read(base,"receipt.json",65536)
    activated=read(base,"Activation/receipt.json",8192)
    world=sealed(raw,world_pin,65536)
    arm=sealed(activated,activation_pin,8192)
    return false unless world&&arm&&arm["world_sha256"]==world_pin&&world["files"].is_a?(Hash)&&
      scoped_assets_ok?(base,world,count)&&(!expanded||world['candidate_maps']==count)&&
      (mine_mode ? world['rekeyed_first_mine']==true&&world['first_mine_source_armed']==false : !world['rekeyed_first_mine'])&&
      (expanded ? (world["rekeyed_motostoke"]==true&&world["motostoke_source_armed"]==false) : !world["rekeyed_motostoke"])
    read_scope=->(plane,rel) {
      case plane
      when :world then read(base,rel,MAX_ASSET) if world["files"].key?(rel)
      when :activation then read(base,"Activation/#{rel}",100000) if arm["source_pins"].key?(rel)
      end
    }
    world_boot=WORLDFILES.to_h do |path|
      bytes=read_scope.call(:world,path)
      return false unless pinned?(bytes,world["files"][path],100000)
      [path,bytes]
    end
    bridge=read(base,"Activation/GalarRoute2RailBridge.rb",100000)
    return false unless pinned?(bridge,bridge_pin,100000)
    decode=->(buffer){Marshal.load(buffer)}
    loading=->(name,bytes){
      next false unless guard.call&&name.match?(/\AGalar[A-Za-z0-9]+\.rb\z/)&&bytes.frozen?
      eval(bytes,TOPLEVEL_BINDING,name,1)
      true
    }
    southern=nil
    if expanded
      packet=sealed(read(base,"Activation/Motostoke/host-packet.json",8192),motostoke_plan_pin,8192)
      return false unless packet&&packet["schema"]=="galar-g02-motostoke-windows-source-packet-v1"&&
        packet.values_at("world","rail_activation","map_count","game_opened","installed","installer","save_files")==
          [world_pin,activation_pin,count,false,false,false,0]
      raw_loader=read(base,"Activation/Motostoke/GalarMotostokeActivation.rb",100000)
      return false unless pinned?(raw_loader,packet["motostoke_loader"],100000)&&
        loading.call("GalarMotostokeActivation.rb",raw_loader)==true
      read_motostoke=->(path){
        if path.start_with?("Motostoke/")
          read(base,"Activation/#{path}",100000)
        elsif world["files"].key?(path)
          read(base,path,MAX_ASSET)
        end
      }
      southern=BlueGalarMotostokeActivation.prepare(read:read_motostoke,load_source:loading,decode:decode,
        isolated:guard,world:world,revision:world_pin,manifest_pin:packet["motostoke_activation"])
      return false unless southern.is_a?(Proc)
    end
    first_mine=nil
    if mine_mode
      loader=read(base,"Activation/FirstMine/GalarFirstMineActivation.rb",100000)
      return false unless pinned?(loader,first_mine_loader_pin,100000)&&loading.call("GalarFirstMineActivation.rb",loader)==true
      read_mine=->(path){
        if path.start_with?("FirstMine/")
          read(base,"Activation/#{path}",100000)
        elsif world["files"].key?(path)
          read(base,path,MAX_ASSET)
        end
      }
      first_mine=BlueGalarFirstMineActivation.prepare(read:read_mine,load_source:loading,decode:decode,isolated:guard,
        world:world,revision:world_pin,manifest_pin:first_mine_pin,edition:edition)
      return false unless first_mine.is_a?(Proc)
    end
    opened=false
    # Boot publication accepts only the sealed stock index plus exactly six
    # guarded peers. Map and graph bytes were checked by scoped_assets_ok?.
    world_live=->(maps,digest,pin){
      next false unless guard.call&&[maps[:city][:id],maps[:wedgehurst_hall][:id],maps[:meetup][:id],maps[:wild_hall][:id]]==
        [7001,7023,7038,7099]&&digest==arm["rail"]&&pin==world["files"]["Runtime/rail-world-audit.json"]
      idx=load_data("Data/MapInfos.rxdata")
      graph=load_data("Data/map_connections.dat")
      idx.is_a?(Hash)&&maps.values.all?{|r|idx.key?(r[:id])}&&graph.is_a?(Array)&&
        graph.all?{|edge|edge.size>=6&&!PEERS.include?(edge[0])&&!PEERS.include?(edge[3])}
    }
    @attempted=true
    return false unless loading.call("GalarOpeningBootHost.rb",world_boot[WORLDFILES[0]])&&
      loading.call("GalarRoute2RailBridge.rb",bridge)
    mount=BlueGalarRoute2RailBridge.prepare(root:base,read:read_scope,world:raw,world_pin:world_pin,
      activation:activated,activation_pin:activation_pin,engine_load:loading,decode:decode,isolated:guard,
      opening_ready:-> {opened&&BlueGalarOpeningLifecycleV2.preview_spawn==START},
      world_live:world_live)
    return false unless mount
    # Do not register the title hook until both halves are ready. At this
    # point boot runs synchronously before the real title can be entered.
    title_bridge=nil
    opened=BlueGalarOpeningBootHost.boot!(root:base,
      manifest:world_boot[WORLDFILES[1]],manifest_pin:world["files"][WORLDFILES[1]],
      receipt:world_boot[WORLDFILES[2]],receipt_pin:world["files"][WORLDFILES[2]],isolated:guard,
      engine_load:loading,decode_asset:decode,live_dex:-> {load_data("Data/regional_dexes.dat")},
      journey_ready:journey_ready,appearance:->(_starter){edition==:sword ? :ZACIAN : :ZAMAZENTA},
      link_region:->(mod){title_bridge=mod;true},rng:Random.new)==true
    return false unless opened&&title_bridge.is_a?(Module)&&
      BlueGalarOpeningLifecycleV2.preview_spawn==START&&mount.call==true
    return false if expanded&&southern.call!=true
    return false if route2_wild_pin&&(!expanded||!wire_r02_wild(base,world,world_pin,route2_wild_pin,loading,guard,edition))
    return false if mine_mode&&first_mine.call!=true
    BlueRegionStart.singleton_class.prepend(title_bridge)
    @complete=true
  rescue StandardError
    false
  end

  def self.wire_r02_wild(base,world,revision,pin,loading,guard,edition)
    path="Activation/Route2Wild/"
    raw=read(base,path+"receipt.json",24000)
    r=sealed(raw,pin,24000)
    return false unless r&&r.values_at("map","revision","map_sha256","native","armed","field_methods_active")==
      [7012,revision,world["files"]["Data/Map7012.rxdata"],false,false,false]&&
      r["grass"].is_a?(Array)&&r["grass"].size==r["effective_ground_grass"]&&r["size"].is_a?(Array)&&r["size"].size==2
    {"GalarRoute2WildSource.rb"=>"script_sha256","GalarRoute2HiddenEncounters.rb"=>"hidden_loader_sha256"}.each do |f,k|
      script=read(base,path+f,100000)
      return false unless pinned?(script,r[k],100000)&&loading.call(f,script)==true
    end
    source=BlueGalarRoute2WildSource.prepare(revision:revision,map_pin:r["map_sha256"],grass:r["grass"],
      width:r["size"][0],height:r["size"][1],verify:BlueGalarRoute2RailBridge.method(:verify_wild_map?).to_proc,
      eligible:BlueGalarRoute2RailBridge.method(:wild_ready?).to_proc,edition:->(_owner){edition})
    source&&BlueGalarRoute2HiddenEncounters.install!(table:source,isolated:guard)==true
  end

  def self.verified_dir(path)
    return nil unless path.is_a?(String)&&File.directory?(path)&&!File.symlink?(path)
    File.realpath(path)
  end
  def self.under?(root,path)
    path.downcase.start_with?(root.downcase+File::SEPARATOR)
  end
  def self.read(base,relative,limit)
    p=base
    return nil unless relative.split("/").all?{|x|!x.empty? && !%w[. ..].include?(x)&&
      !x.include?("\\")&&!x.include?(":")&&(p=File.join(p,x))&&!File.symlink?(p)}
    return nil unless File.file?(p)&&under?(base,File.realpath(p))&&File.size(p).between?(1,limit)
    File.binread(p,limit+1).freeze
  end
  def self.hex?(p);p.is_a?(String)&&p.match?(/\A[0-9a-f]{64}\z/);end
  def self.pinned?(b,p,limit)
    b.is_a?(String)&&b.bytesize.between?(1,limit)&&hex?(p)&&BlueGalarRailEngineEnvelope.sha256(b)==p
  end
  def self.sealed(b,p,limit)
    return nil unless pinned?(b,p,limit)
    obj=BlueGalarRailEngineEnvelope.parse(b)
    obj if obj.is_a?(Hash)
  end
  def self.scoped_assets_ok?(base,world,count)
    files=world["files"].select{|name,_|name.start_with?("Data/")||
      (count>=18&&(name.start_with?("Graphics/")||name.start_with?("Audio/")))}
    maps=files.keys.grep(/\AData\/Map[0-9]{4}\.rxdata\z/)
    maps.size==count&&files.all?{|name,pin|pinned?(read(base,name,MAX_ASSET),pin,MAX_ASSET)}
  end
  private_class_method :wire_r02_wild,:verified_dir,:under?,:read,:hex?,:pinned?,:sealed,:scoped_assets_ok?
end
