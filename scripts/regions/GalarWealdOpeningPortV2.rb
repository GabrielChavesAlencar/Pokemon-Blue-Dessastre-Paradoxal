# Inert until the hosted Windows candidate passes its full opening boot.
module BlueGalarWealdOpeningPortV2
  MAPS={7000=>[51,33,"QA_Galar_Peer_7000"],7021=>[39,14,"QA_Galar_Home_7021"],
        7022=>[50,72,"QA_Galar_Weald_7022_V2"]}.transform_values(&:freeze).freeze
  HOME=[7021,7,7,2].freeze
  def self.bind!(manifest:,outer_ready:,verified_load:,verify_live:,appearance_role:)
    return false if @attempted||!defined?(BlueGalarWealdChapter)||!defined?(BlueGalarWealdNativeRecovery)||
      !defined?(BlueGalarWealdBattleRuntime)||!defined?(BlueGalarWealdDoor)||!defined?(EventHandlers)||
      !defined?(PokemonGlobalMetadata)||!Object.private_method_defined?(:pbStartOver)||
      ![outer_ready,verified_load,verify_live,appearance_role].all?{|p|p.is_a?(Proc)}||
      !manifest.is_a?(Hash)||!manifest["files"].is_a?(Hash)||!manifest["maps"].is_a?(Hash)
    files=manifest["files"]
    catalog=verified_load.call("Data/Tilesets.rxdata",files["Data/Tilesets.rxdata"])
    return false unless catalog.is_a?(Array)
    planes={}
    MAPS.each do |id,(w,h,atlas)|
      path="Data/Map#{id}.rxdata"
      map=verified_load.call(path,files[path])
      role=map && catalog[map.tileset_id]
      pinned=BlueGalarOpeningLifecycleV2::EVENTS[id]
      return false unless role&&[map.width,map.height,role.tileset_name]==[w,h,atlas]&&
        map.events.keys.sort==pinned&&manifest["maps"][id.to_s]==pinned&&map.encounter_list.empty?
      return false if id==HOME.first && !dry_home?(map,role)
      planes[id]=Marshal.dump(map.data).freeze
    end
    @attempted=true
    def_ready=-> { @bound==true && outer_ready.call==true }
    home_pin=files.fetch("Data/Map7021.rxdata").dup.freeze
    role_pin=files.fetch("Data/Tilesets.rxdata").dup.freeze
    home=-> {
      next false unless def_ready.call==true
      map=verified_load.call("Data/Map7021.rxdata",home_pin)
      roles=verified_load.call("Data/Tilesets.rxdata",role_pin)
      role=map&&roles&&roles[map.tileset_id]
      !!(role&&role.tileset_name==MAPS[HOME.first][2]&&map.events.keys.sort==[1,7208]&&
        Marshal.dump(map.data)==planes[HOME.first]&&dry_home?(map,role))
    }
    active=->(map,rev){
      def_ready.call==true&&rev==BlueGalarWealdChapter::REVISION&&map&&planes.key?(map.map_id)&&
        verify_live.call(map,planes.fetch(map.map_id),files.fetch("Data/Map#{map.map_id}.rxdata"))==true
    }
    appar=->(starter){
      next nil unless def_ready.call==true
      species=appearance_role.call(starter)
      [:ZACIAN,:ZAMAZENTA].include?(species)&&GameData::Species.exists?(species)&&
          pbResolveBitmap("Graphics/Pokemon/Front/#{species}") ? species : nil
    }
    rescue_home=->(map,player){
      map.equal?($game_map)&&player.equal?($game_player)&&BlueGalarWealdNativeRecovery.arrived?
    }
    BlueGalarWealdNativeRecovery.bind!(verified_home:home)
    BlueGalarWealdChapter.attach!(revision:BlueGalarWealdChapter::REVISION,verify_map:active,
      appearance:appar,recover_at:rescue_home,scope_ready:def_ready)
    @bound=true
  rescue StandardError
    false
  end
  def self.bound?
    @bound==true
  end
  def self.after_mom(meta)
    return nil unless bound?&&meta&&meta.equal?($PokemonGlobal)
    rescue_receipt=BlueGalarWealdChapter.read_weald(meta)
    gift_receipt=BlueGalarWealdChapter.read_mom(meta)
    return nil unless rescue_receipt&&gift_receipt&&
      rescue_receipt[:milestone]==BlueGalarWealdChapter::RETURN&&gift_receipt[:milestone]==BlueGalarWealdChapter::MOM&&
      rescue_receipt.values_at(:schema,:owner_id,:starter_personal_id)==gift_receipt.values_at(:schema,:owner_id,:starter_personal_id)
    rescue_receipt
  end
  def self.dry_home?(map,role)
    x,y=HOME[1,2]
    tiles=(0...map.data.zsize).map{|z|map.data[x,y,z]}.reject(&:zero?)
    !tiles.empty?&&tiles.all?{|t|(role.passages[t]&15)!=15&&role.terrain_tags[t]!=10}&&
      map.events.values.none?{|e|[e.x,e.y]==[x,y]}
  end
  private_class_method :dry_home?
end
