# encoding: UTF-8
# Explicit INACTIVE native bridge. Load only in combined QA clone after all
# G1-G8 and the central geometry loader have been bound. No auto-mount.
require "json"
require "digest"
module MapIDGalarFinaleMount
  extend self
  ROOT="Data/blue-galar-finale"
  CLASSES=%w[MapIDGalarFinale.rb NativeTrainerRunner.rb NativeWildRunner.rb NativeMaxRaidRunner.rb NativeSceneRunner.rb VerifiedGeometryDrivers.rb NativeCutsceneDrivers.rb NativeQuestItems.rb NativeLocalTitle.rb].freeze
  def load_modules(root)
    return if @loaded
    CLASSES.each{|n|require File.expand_path(File.join(root,n))}
    @loaded=true
  end
  def starter
    s=$PokemonGlobal&.instance_variable_get(MapIDNativeRegions::G_STATE)
    return nil unless s.is_a?(Hash) && s[:owner_id]==$player.id && s[:phase]==:granted && s[:starter].is_a?(Hash)
    s[:starter][:species].to_s.upcase
  end
  def exact_body(role)
    mid=@maps[role];b=@bodies[mid]
    return nil unless b && File.file?(b[:path]) && Digest::SHA256.file(b[:path]).hexdigest==b[:sha256]
    b[:sha256]
  end
  def transfer(mid,x,y,d)
    return false unless @bodies[mid] && d.is_a?(Integer) && [2,4,6,8].include?(d)
    pbFadeOutIn{BlueRegionTravel.move_to([mid,x,y,d])}
    [$game_map.map_id,$game_player.x,$game_player.y]==[mid,x,y]
  end
  def identity_guard(pk,s)
    return nil unless pk && pk.personalID==s[:pid] && pk.species.to_s==s[:species] && pk.form==s[:form]
    # Native runner's pbStartBattle witness rejects replacement of this exact
    # Pokémon inside existing regional encounter hooks. Never manufacture KO.
    yield
  end
  def discover_sprite(key)
    sprites=@catalog.fetch("sprites")
    choices={
      "Mom"=>%w[NPC_SWSH_Mom NPC_B2W2_Mom],
      "Hop"=>%w[NPC_SWSH_Hop NPC_SWSH_Youngster],
      "Gift"=>%w[object_ball itemball NPC_SWSH_LeagueStaff_Man],
      "Sonia"=>%w[NPC_SWSH_Sonia NPC_XY_Scientist_Woman NPC_SWSH_Office_Worker_Woman],
      "Yamper"=>%w[Followers/YAMPER Followers/835 NPC_SWSH_Youngster],
      "Eternatus"=>%w[Followers/ETERNATUS Followers/890 NPC_SWSH_Rose],
      "Zacian"=>%w[Followers/ZACIAN Followers/888 NPC_SWSH_LeagueStaff_Man],
      "Zamazenta"=>%w[Followers/ZAMAZENTA Followers/889 NPC_SWSH_LeagueStaff_Man],
      "Staff"=>%w[NPC_SWSH_LeagueStaff_Man NPC_SWSH_Youngster],
      "Piers"=>%w[NPC_SWSH_Piers NPC_SWSH_Gentleman],
      "Opal"=>%w[NPC_SWSH_Opal NPC_SWSH_Beauty],
      "Assistant"=>%w[NPC_XY_Scientist_Woman NPC_SWSH_Office_Worker_Woman]
    }
    c=Array(choices[key]||sprites[key]).map{|x|x.sub(/\.png\z/,"")}
    c+=%w[NPC_SWSH_LeagueStaff_Man NPC_SWSH_Youngster]
    hit=c.find{|n|File.file?(File.join("Graphics","Characters",n+".png"))}
    @fallbacks<<[key,hit] if hit && hit!=c.first && !@fallbacks.include?([key,hit])
    hit
  end
  SPRITE_KEYS={
    enter_wyndon:"Staff",register:"Staff",dream_ball:"Staff",locker_semis:"Staff",marnie:"Marnie",hop_semis:"Hop",
    hotel:"Hop",eric_chase1:"MacroCosmosMan",eric_1:"MacroCosmosMan",eric_chase2:"MacroCosmosMan",eric_2:"MacroCosmosMan",
    eric_chase3:"MacroCosmosMan",eric_3:"MacroCosmosMan",piers_station:"Piers",monorail:"Staff",elijah:"MacroCosmosMan",
    lift_1:"MacroCosmosWoman",lift_2:"MacroCosmosWoman",lift_3:"MacroCosmosWoman",oleana:"Oleana",rose_leon_scene:"Rose",
    locker_finals:"Staff",bede:"Bede",nessa:"Nessa",fourth_leader:"Bea",raihan:"Raihan",hop_encourage:"Hop",
    broadcast:"Leon",return_postwick:"Hop",relics:"Gift",plant_arrive:"Oleana",rose:"Rose",summit_leon:"Leon",
    eternatus:"Eternatus",eternamax:"Eternatus",early_choice:"Hop",early_capture:"Zacian",recovery:"Hop",locker_champion:"Staff",
    leon:"Leon",local_title:"Staff",mom_post:"Mom",charmander_gift:"Gift",hop_post:"Hop",sonia_book:"Sonia",return_artifacts:"Gift",
    brother_weald:"Sordward",sonia_scan:"Sonia",turffield_raid:"Staff",hulbury_raid:"Nessa",motostoke_raid:"Staff",
    lab_brothers:"Sordward",lab_spy:"Sonia",stow_raid:"Staff",ballonlea_bede:"Bede",circhester_raid:"Staff",
    hammerlocke_raid:"Raihan",post_plant_unlock:"Sonia",brother_plant:"Sordward",angry_hero:"Zamazenta",hero_rescue:"Hop",
    primary_capture:"Zacian",apologies:"Shielbert",hop_catches_hero:"Hop",hop_final:"Hop",story_end:"Hop",
    second_capture:"Zamazenta",battle_tower_reopen:"Staff",type_null_gift:"Staff",rare_milo:"Staff",rare_nessa:"Nessa",
    rare_kabu:"Staff",rare_stow:"Staff",rare_bede:"Bede",rare_opal:"Opal",rare_circhester:"Staff",rare_raihan:"Raihan"
  }.freeze
  def sprite_for(key)
    name=SPRITE_KEYS[key]||"Staff"
    if key==:fourth_leader
      name=@edition.call.to_s=="shield" ? "Allister" : "Bea"
    elsif [:early_capture,:primary_capture,:second_capture,:angry_hero].include?(key)
      s=@host.saved_state
      chosen=s && (s[:pair_choice] || (s[:edition]=="sword" ? "ZACIAN" : "ZAMAZENTA"))
      chosen=(chosen=="ZACIAN" ? "ZAMAZENTA" : "ZACIAN") if [:second_capture,:angry_hero].include?(key)
      name=chosen=="ZAMAZENTA" ? "Zamazenta" : "Zacian"
    end
    discover_sprite(name)
  end
  def eligible?(key)
    return false unless @host && @host.region_key=="GALAR" && @host.eighth_badge?
    return true if key==:enter_wyndon && @host.saved_state.nil?
    MapIDGalarFinale.progress.fetch(:next_actions,[]).include?(key)
  end
  def read_rows(root,gate_bindings,reuse_bindings)
    t=JSON.parse(File.read(File.join(root,"event_tables.json"),encoding:"UTF-8"))
    raise "Unanchored finale actions #{t["pending"].map{|a|a["action"]}.inspect}" unless t["pending"].empty?
    contacts={};groups={}
    t["actions"].each do |r|
      key=r["action"].to_sym;role=r["role"].to_sym;mid=@maps[role]
      raise "map role identity #{role}" unless mid==r["map_id"] || mid==r["alternate_map_id"]
      b=@bodies[mid];raise "missing map body #{mid}" unless b && exact_body(role)==b[:sha256]
      raise "signed actor body mismatch #{mid}" if r["native_body_sha256"] && r["native_body_sha256"]!=b[:sha256]
      xy=r.fetch("cell");stand=r.fetch("stand");mode=r.fetch("mode").to_sym;binding=r.fetch("binding")
      external=binding=="reuse-existing-gate"
      reused=binding.start_with?("reuse-") && !external
      proof=external ? gate_bindings[key] : reused ? reuse_bindings[role] : nil
      if external || reused
        raise "missing authenticated existing event binding #{role}/#{key}" unless proof && proof[:map_id]==mid &&
          proof[:xy]==xy && proof[:event_id].is_a?(Integer) && proof[:name].is_a?(String)
        eid=proof[:event_id];original=proof[:name]
      else
        eid=r.fetch("event_id_candidate");original=nil
      end
      raise "event id absent" unless eid.is_a?(Integer) && eid>0
      label=external ? original : "Galar Finale #{mid}:#{eid}"
      group=[mid,eid]
      prior=groups[group]
      raise "event group collision" if prior && (prior[:xy]!=xy || prior[:external]!=external)
      contacts[key]={map_id:mid,event_id:eid,xy:xy,stand:stand,label:label,body_sha256:b[:sha256],mode:mode}
      groups[group]||={map:mid,eid:eid,xy:xy,stand:stand,label:label,mode:mode,keys:[],external:external,reused:reused,original:original}
      groups[group][:keys]<<key
    end
    [contacts,groups]
  end
  def title_finish
    s=@host.saved_state
    receipt=s && s[:receipts] && s[:receipts][:leon]
    return false unless s && s[:done][:leon] && receipt && receipt[:decision]==1 &&
      receipt[:enemy_names]==["Leon"] && @host.eighth_badge?
    # Current installed REGISTRY contains exactly 8 badges, no champion.
    # Complete native regional league (state["leagues"]) and persist owner proof from actual Leon receipt.
    return false unless MapIDGalarFinale::NativeLocalTitle.award($PokemonGlobal,@host.owner_id)
    return false unless @host.local_title?
    pbMessage("Você venceu Leon e conquistou o título de Campeão de Galar!")
    true
  end
  def mount!(root:ROOT,role_maps:,body_sources:,edition_proc:,eight_badges_proc:,
             champion_milestone:nil,gate_bindings:,reuse_bindings:,visual_plan:,door_bindings:,weald_edges_path:,starter_proc:nil)
    raise "Already mounted" if @mounted
    load_modules(root)
    raise "G1 runtime prerequisite" unless MapIDGalarFirstGym.ready?
    @maps=role_maps;@bodies=body_sources;@edition=edition_proc;@champion=champion_milestone
    raise "Current Galar badge registry changed" unless BlueRegions.info("GALAR")["milestones"]==MapIDGalarFinale::NativeLocalTitle::BADGES
    raise "Native league must be separate from badge milestones" unless champion_milestone.nil?
    @catalog=MapIDGalarFinale.load_catalog(File.join(root,"catalog.json"));@fallbacks=[]
    @gate_bindings=gate_bindings;@reuse_bindings=reuse_bindings;@visual_plan=visual_plan.is_a?(String) ? JSON.parse(File.read(visual_plan,encoding:"UTF-8")) : visual_plan;@door_bindings=door_bindings
    raise "Weald body mismatch" unless @bodies[7022] && @bodies[7022][:sha256]=="195bd9fac5bc8df066175f3e62c8aac2688d051e89758248a77969b5c7dc9261"
    raise "Weald edge SHA mismatch" unless Digest::SHA256.file(weald_edges_path).hexdigest=="21a22c0d63b4ae2ed8b981185e1f4fef1fa17964147615383ea7a5e96ed97aa6"
    edges=JSON.parse(File.read(weald_edges_path,encoding:"UTF-8"))
    @weald_edges=Array(edges.is_a?(Hash) ? edges["edges"]||edges["directed_edges"] : edges).map{|v|v.first(3)}.to_h{|v|[v,true]}
    raise "Weald unlock source missing" unless @weald_edges.length==124
    contacts,@groups=read_rows(root,gate_bindings,reuse_bindings)
    MapIDGalarFinale::NativeQuestItems.bind!
    chooser=starter_proc||method(:starter)
    trainers=MapIDGalarFinale::NativeTrainerRunner.new(@catalog,role_maps:@maps)
    # Mark only authenticated summit and raid arenas; upstream league arena
    # metadata is already validated by trainer binding.
    [:summit,:turffield_stadium,:hulbury_stadium,:motostoke_stadium,:stow_stadium,:circhester_stadium,:hammerlocke_stadium].each do |role|
      id=@maps.fetch(role);raise "raid body mismatch" unless exact_body(role)
      m=GameData::MapMetadata.try_get(id);raise "missing raid metadata" unless m && m.flags.is_a?(Array)
      m.flags.push("PowerSpot").uniq!
      m.flags.push("EternaSpot").uniq! if role==:summit
    end
    trainers.bind!;@trainer_runner=trainers
    wild=MapIDGalarFinale::NativeWildRunner.new(@catalog,role_maps:@maps,identity_guard_proc:method(:identity_guard));wild.bind!
    allytype=[:GALARIAN_SWSH_HOP,:GALARIAN_SWSH_YOUNGSTER].find{|v|GameData::TrainerType.exists?(v)}
    raise "missing partner trainer type" unless allytype
    allies=MapIDGalarFinale::NativeRaidAllies.new(@catalog,trainer_type:allytype,starter_proc:chooser,edition_proc:edition_proc)
    raids=MapIDGalarFinale::NativeMaxRaidRunner.new(@catalog,role_maps:@maps,identity_guard_proc:method(:identity_guard),ally_builder:allies);raids.bind!
    geometry=MapIDGalarFinale::VerifiedGeometryDrivers.new(role_maps:@maps,event_tables:contacts,
      connections:{route10_wyndon:{map_id:7010,stance:[27,58],direction:8},monorail_rose:{map_id:7037,stance:[15,21],direction:8}},transfer_proc:method(:transfer))
    visuals=Hash.new
    MapIDGalarFinale::NativeSceneRunner::SPECIAL.each_key{|id|visuals[id]=lambda{|key,host|visual_witness(id,key,host)}}
    scenes_extra=MapIDGalarFinale::NativeCutsceneDrivers.new(geometry:geometry,visuals:visuals,door_witness:method(:door_witness))
    scene_callbacks=geometry.callbacks.merge(scenes_extra.callbacks)
    {"dinner_missing_leon"=>:hotel,"rose_leon"=>:rose_leon,"meet_hop_return"=>:hop_postwick}.each do |id,v|
      scene_callbacks[id]=lambda{|key,role,h|visual_witness(id,key,h) ? {meeting:v} : nil}
    end
    scenes=MapIDGalarFinale::NativeSceneRunner.new(drivers:scene_callbacks)
    gifts=MapIDGalarFinale::NativeGiftRunner.new
    pokemon_gifts=MapIDGalarFinale::NativePokemonGiftRunner.new
    title=MapIDGalarFinale::NativeTitleRunner.new(champion_milestone,title_finish_proc:method(:title_finish))
    runners=trainers.callbacks.merge(
      wild:lambda{|key,role,data,token,h|d=data["wild"];d && %w[story_raid_capture forced_dynamax_raid forced_dynamax_solo].include?(d["kind"]) ? raids.call(key,role,data,token,h) : wild.call(key,role,data,token,h)},
      scene:scenes.method(:call),title:title.method(:call),
      gift:lambda{|key,role,data,token,h|(%w[CHARMANDER TYPENULL].include?(data["id"]) ? pokemon_gifts : gifts).call(key,role,data,token,h)},
      eight_badges:eight_badges_proc,body_digest:method(:exact_body),title_owned:lambda{MapIDGalarFinale::NativeLocalTitle.owned?($PokemonGlobal,$player.id)})
    @host=MapIDGalarFinale::EngineHost.new(contacts:contacts,role_maps:@maps,runners:runners,
      eighth_milestone:"DRAGON",champion_milestone:champion_milestone,gym_edition_proc:edition_proc,starter_proc:chooser)
    MapIDGalarFinale.configure!(@host,@catalog,allow_early_hero:false)
    Game_Map.prepend(Engine) unless Game_Map.ancestors.include?(Engine)
    @mounted=true
    true
  end
  def mounted?;@mounted==true;end
  def fallbacks;@fallbacks.dup;end
  def group(id,eid);@groups[[id,eid]];end
  def native_event(map,id,eid,xy,label,script,sprite=nil,through=false,trigger=0)
    e=RPG::Event.new(*xy);e.id=eid;e.name=label
    p=e.pages.first;p.trigger=trigger;p.through=through
    p.graphic.character_name=sprite||"";p.graphic.direction=2
    p.list=[RPG::EventCommand.new(355,0,[script]),RPG::EventCommand.new(0,0,[])]
    v=Game_Event.new(id,e,map)
    v.instance_variable_set(:@mapid_galar_finale_owned,true);map.events[eid]=v;v
  end
  def refresh_actor(event,sprite,through)
    raw=event.instance_variable_get(:@event)
    return false unless raw && raw.pages && raw.pages.first
    page=raw.pages.first
    return true if page.graphic.character_name==sprite.to_s && page.through==through
    page.graphic.character_name=sprite.to_s;page.through=through
    event.instance_variable_set(:@page,nil)
    event.refresh
    true
  end
  def inject(map,id)
    return unless mounted? && @host.region_key=="GALAR" && @host.eighth_badge? && !map.instance_variable_get(:@blue_lab_terrain_probe)
    @groups.each_value do |g|
      next if g[:map]!=id || g[:external]
      key=g[:keys].find{|k|eligible?(k)}
      event=map.events[g[:eid]]
      if event && event.instance_variable_get(:@mapid_galar_finale_owned)
        refresh_actor(event,key ? sprite_for(key) : "",!key)
        next
      end
      next unless key || !g[:reused]
      if event
        raise "unexpected native stage actor #{id}/#{g[:eid]}" unless g[:reused] && event.name==g[:original] && [event.x,event.y]==g[:xy]
      end
      collision=map.events.values.any?{|v|v!=event && [v.x,v.y]==g[:xy]}
      raise "stage contact occupied #{id}/#{g[:xy]}" if collision
      sprite=key ? sprite_for(key) : ""
      raise "Missing finale actor sprite #{key}" if key && sprite.to_s.empty?
      native_event(map,id,g[:eid],g[:xy],g[:label],"MapIDGalarFinaleMount.dispatch(self,#{g[:eid]})",sprite,!key,0)
    end
    inject_support(map,id)
  end
  def dispatch(interpreter,eid)
    return :unavailable unless mounted? && $game_map && interpreter.equal?(pbMapInterpreter)
    g=group($game_map.map_id,eid);return :unknown unless g && !g[:external]
    keys=g[:keys].select{|k|eligible?(k)}
    return :locked if keys.empty?
    key=keys.first
    if keys.length>1
      answer=pbMessage("O que deseja fazer?",keys.map{|k|k.to_s.tr("_"," ")}+["Cancelar"],keys.length+1)
      key=keys[answer];return :cancelled unless key
    end
    result=MapIDGalarFinale.interact(interpreter,key)
    inject($game_map,$game_map.map_id) if result==:advanced
    result
  end
  # Central gate invokes this BEFORE original transfer; :advanced means our
  # certified scene already transferred. :already_done permits normal crossing.
  def gate_before_transfer(interpreter,key)
    return :unavailable unless mounted?
    key=key.to_sym
    return :already_done if MapIDGalarFinale.complete?(key)
    result=MapIDGalarFinale.interact(interpreter,key)
    inject($game_map,$game_map.map_id) if result==:advanced
    return :continue_transfer if result==:advanced && ![:enter_wyndon,:monorail].include?(key)
    result
  end
  def weald_open?
    mounted? && @host.region_key=="GALAR" &&
      MapIDGalarFinale.complete?(:broadcast) && MapIDGalarFinale.complete?(:return_postwick)
  end
  module Engine
    def setup(id,*a,&b)
      r=super
      MapIDGalarFinaleMount.inject(self,id)
      r
    end
    def playerPassable?(x,y,d,self_event=nil)
      if @map_id==7022 && MapIDGalarFinaleMount.weald_open? && MapIDGalarFinaleMount.weald_edge?(self,x,y,d,self_event)
        return true
      end
      super
    end
  end
  def weald_edge?(map,x,y,d,self_event)
    return false unless @weald_edges[[x,y,d]]
    dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[d]
    tx=x+dx;ty=y+dy
    return false unless map.valid?(tx,ty)
    !map.events.values.any?{|e|e!=self_event && [e.x,e.y]==[tx,ty] && !e.through && !e.instance_variable_get(:@erased)}
  end
end
# Runtime support actors are created before spriteset construction, hidden
# until the exact owning scene is eligible. No duplicate visible role.
module MapIDGalarFinaleMount
  def support_sprite(key)
    if key=="OppositeHero"
      s=@host.saved_state
      first=s && (s[:pair_choice] || (s[:edition]=="sword" ? "ZACIAN" : "ZAMAZENTA"))
      key=first=="ZACIAN" ? "Zamazenta" : "Zacian"
    end
    discover_sprite(key)
  end
  def inject_support(map,id)
    @visual_plan.each do |scene,plan|
      next unless plan["map_id"]==id
      active=eligible?(plan["action"].to_sym)
      plan["actors"].each do |a|
        eid=a["event_id"];xy=a["cell"];sprite=active ? support_sprite(a["sprite_key"]) : ""
        raise "missing native cutscene sprite #{a["sprite_key"]}" if active && sprite.to_s.empty?
        e=map.events[eid]
        if e
          raise "support event id occupied #{id}/#{eid}" unless e.instance_variable_get(:@mapid_galar_finale_owned)
          refresh_actor(e,sprite,true)
        else
          # Through, hidden support actors cannot obstruct normal walking.
          # On activation their positions are verified against every stage/gate.
          native_event(map,id,eid,xy,"Galar Finale support #{scene}:#{eid}","",sprite,true,0)
        end
      end
    end
  end
  def move_support(e,target)
    return true if [e.x,e.y]==target
    dx=target[0]-e.x;dy=target[1]-e.y
    move_cmd={[0,1]=>1,[-1,0]=>2,[1,0]=>3,[0,-1]=>4}[[dx,dy]]
    return false unless move_cmd && respond_to?(:pbMoveRoute,true)
    # Native Essentials move route; wait for completion and verify actual cell.
    pbMoveRoute(e,[move_cmd],true)
    [e.x,e.y]==target
  end
  def visual_witness(id,key,host)
    plan=@visual_plan[id];c=host.active_contact
    return nil unless plan && plan["action"]==key.to_s && plan["map_id"]==$game_map.map_id && c
    actor=$game_map.events[c[:event_id]]
    return nil unless actor && actor.character_name && !actor.character_name.empty?
    actor_ids=[c[:event_id]]
    plan["actors"].each do |a|
      e=$game_map.events[a["event_id"]]
      return nil unless e && e.instance_variable_get(:@mapid_galar_finale_owned) &&
        !e.character_name.to_s.empty? && ([e.x,e.y]==a["cell"] || [e.x,e.y]==a["move_to"])
      return nil if a["move_to"] && !move_support(e,a["move_to"])
      actor_ids<<a["event_id"]
    end
    if id=="hop_catches_opposite"
      s=host.saved_state
      primary=s[:pair_choice] || (s[:edition]=="sword" ? "ZACIAN" : "ZAMAZENTA")
      other=primary=="ZACIAN" ? "ZAMAZENTA" : "ZACIAN"
      native=@trainer_runner.foe("hop_final_#{s[:starter].downcase}_#{other.downcase}")
      return nil unless native.party.any?{|p|p.species.to_s==other && p.form_simple==1}
    end
    {native:true,map_id:$game_map.map_id,actor_ids:actor_ids,positions:actor_ids.map{|eid|e=$game_map.events[eid];[e.x,e.y]}}
  end
  def door_witness(id,key,host)
    b=@door_bindings[id]||@door_bindings[id.to_sym]
    return nil unless b && b[:map_id]==$game_map.map_id
    e=$game_map.events[b[:event_id]]
    return nil unless e && e.name==b[:name] && [e.x,e.y]==b[:xy]
    raw=e.instance_variable_get(:@event);return nil unless raw && raw.pages.first && !raw.pages.first.through
    before=raw.pages.first.object_id
    page=Marshal.load(Marshal.dump(raw.pages.first));page.through=true
    # The guarded transfer command remains identical; controller receipt is
    # still required before any traversal. This is the actual open page.
    raw.pages[0]=page;e.instance_variable_set(:@page,nil);e.refresh
    return nil unless e.through && raw.pages.first.object_id!=before
    {native:true,map_id:$game_map.map_id,event_id:b[:event_id],prior_page:before,
      after_page:raw.pages.first.object_id,open:true}
  end
end
