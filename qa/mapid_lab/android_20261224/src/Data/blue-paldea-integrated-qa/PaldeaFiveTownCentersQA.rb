# frozen_string_literal: true
# INACTIVE QA candidate. Explicit binding only after physical preimages are verified.
# Does not alter Glaseado, Los Platos, prior 3 centers, blackout, graphics, terrain, saves or other regions.
module PaldeaFiveTownCentersQA
  GRAPHIC="NPC_SV_Nurse"
  CALL="PaldeaFiveTownCentersQA.action(@event_id,get_character(0))"
  BLACKOUT_SHA="b43ef6b771be7d018bae48f0a360a5207f430868b742609abf5d44e85804e706"
  # eid, name, dimensions, seat, front, player-facing, native NPC-facing, invariant anchors
  SPECS={
    8002=>[9894,"Paldea: Mesagoza west outdoor Pokemon Center nurse [QA]",[100,89],[14,49],[14,50],8,2,
      {13=>[0,50,"Paldea: west road from Mesagoza [QA]"],14=>[99,46,"Paldea: east road from Mesagoza [QA]"]}],
    8003=>[9895,"Paldea: Cortondo west outdoor Pokemon Center nurse [QA]",[110,50],[20,23],[20,24],8,2,
      {1=>[40,24,"Paldea: Cortondo reception entrance [QA]"],7=>[68,26,"Paldea: road back from Cortondo [QA]"]}],
    8004=>[9896,"Paldea: Artazon west outdoor Pokemon Center nurse [QA]",[104,64],[11,30],[10,30],6,4,
      {1=>[0,29,"Paldea: South Province Area Three via Artazon [QA]"],4=>[13,30,"Paldea: Artazon Sunflora 2 [QA]"],6=>[13,31,"Paldea: Artazon Sunflora 4 [QA]"]}],
    8005=>[9897,"Paldea: Levincia north outdoor Pokemon Center nurse [QA]",[133,94],[36,12],[36,13],8,2,
      {1=>[49,52,"Paldea: Levincia gym door [QA]"],8=>[33,64,"Paldea: Mr Walksabout by the Pokemon Center [QA]"],116=>[46,0,"Paldea: 8005 > 8023"]}],
    8006=>[9898,"Paldea: Cascarrafa west outdoor Pokemon Center nurse [QA]",[105,74],[20,40],[19,40],6,4,
      {2=>[0,39,"Paldea: Cascarrafa road to Asado [QA]"],7=>[63,67,"Paldea: Cascarrafa southeast road to West Province One [QA]"]}]
  }.freeze
  NATIVE=[8002,8003,8004,8006].freeze
  PINS={
    "Data/blue-paldea-integrated-qa/PaldeaBlackoutTravelQA.rb"=>BLACKOUT_SHA,
    "Graphics/Characters/NPC_SV_Nurse.png"=>"4366424b12c83383fcbb63eaaaf39e54332145d717c8006b4735fb87f27c97e6",
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8",
    "Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR110LoteAtestadoQA.rb"=>"fb1a99778072e4b638d4abb6b907126449f430babb6fcad5ec285311e464df30",
    "Data/blue-paldea-opening/NativePort.rb"=>"c17b69ace870e1bc9d3179b5d7d4298750648588c103009db16d31878cdc2fdc",
    "Data/blue-paldea-opening/Raster.rb"=>"97476d38a3eec9616bcc77a9c3518d2eb948246ab8b659789bf0c130dc9d439a",
    "Data/blue-paldea-opening/DonorTilesets.rxdata"=>"1f0bc9ba60c716ebcfe183f43a86b3bc2ac6d8c4aad25046ac5a2265f650fdc5",
    "Data/blue-paldea-opening/Map8002.rxdata"=>"cf67d884af2f1102ccc9aae296289b20d093a219c243b64c3b28613560bf6f10",
    "Data/blue-paldea-opening/Map8003.rxdata"=>"260f5fd084a4bcbc79984ff45af2a466f9cfad198e9b2b4dc4622dc5e4806748",
    "Data/blue-paldea-opening/Map8004.rxdata"=>"0813cd7cd61418c80f7773e5cc9dadc03854d7c1cfc4b749af507dc0bf16bb45",
    "Data/blue-paldea-campaign-android/Map8005.rxdata"=>"8ad8b7a2887be83b32427438e86c86d9a4a8f75f5dd8b746f35134787a0f9201",
    "Data/blue-paldea-campaign-android/Role8005.rxdata"=>"54932afa32a4af3018c93e03b09a5b98f2557e7445eebcf41b8ed09a1b1aa09c",
    "Data/blue-paldea-opening/Map8006.rxdata"=>"83cb7a3bca5583b9d604db97ed02015f68380b010c2759cdac76c4ada415c7e4",
    "Data/blue-paldea-integrated-qa/PaldeaOpenCortondoQA.rb"=>"8d7ea221422b04e077db1d86bd25bf2d0dcefda648023a5483470aa62dad4a24",
    "Data/blue-paldea-integrated-qa/PaldeaOpenCortondoOrchardAndHallP05QA.rb"=>"9b70dde32e5d8632eac24b16c08d70057b389bcfb5c2c73fc5834d28fbda28ec",
    "Data/blue-paldea-integrated-qa/PaldeaOpenArtazonFacadeP06QA.rb"=>"21055a66544dc30968d63f80041c88a24958340b9624de6aa8abbb86f67fc0b7",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkCascaTrunksP08QA.rb"=>"70b80285937c74bc4020e7beaaa5611219e6542e3f7948eb3342ba29a7a7a0f1",
    "Data/blue-paldea-integrated-qa/PaldeaOpenLevincia8005QA.rb"=>"b55fe2df01878ba936e5390d6426274c4b54af6ca162ce84756379cbf1b60564",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasMesagozaPlazaP04QA.rb"=>"231ebc1fc763f3e6d50214c81c9abe00f436c29c3c1a7a5a9608852ec7710107",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasLevinciaHallP07QA.rb"=>"051faca8a94fc924da1ed7db9e3f3a9b34838755969b705b00a73d01ae26653d",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasEightMapsFromFinalPdfQA.rb"=>"7c6fcb292f09dc68d7434d3ae512155d2ea8ab8db14f72fd81193fe3672b6add",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"=>"e295ceca0d3a7bc079693af2b665cc1e10411e774781cc028070b6bcecef2698",
    "Data/blue-paldea-integrated-qa/PaldeaUrbanNaturalGroundAtlasQARev1.rb"=>"4532e54edfa902ffefb18f97f9392d92cac6375d1c701fe57da54130720b7b29"
  }.freeze
  def self.freeze_tree(value)
    case value
    when Array then value.each{|x|freeze_tree(x)}
    when Hash then value.each{|k,v|freeze_tree(k);freeze_tree(v)}
    end
    value.freeze
  end
  freeze_tree(SPECS)
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.note(s)
    Paldea02.note(s) if defined?(Paldea02)
  rescue StandardError
    nil
  end
  class VerifiedCenterAdapter
    def verified_sha256; BLACKOUT_SHA; end
    def eligible?(global,candidate)
      row=SPECS[candidate[0]]
      row && candidate==[candidate[0],*row[4],row[5]] && PaldeaFiveTownCentersQA.owned? &&
        global && global.equal?($PokemonGlobal) && defined?(PaldeaBlackoutTravelQA) &&
        PaldeaBlackoutTravelQA.owned? && PaldeaBlackoutTravelQA.good?(candidate)
    rescue StandardError,ScriptError
      false
    end
    def register!(global,candidate)
      return false unless eligible?(global,candidate)
      old=PaldeaBlackoutTravelQA.native_center(global).dup
      begin
        PaldeaBlackoutTravelQA.write_center(global,candidate)
        return true if PaldeaBlackoutTravelQA.native_center(global)==candidate
      rescue StandardError,ScriptError
        # Restore old center receipt, never a save/file.
      end
      PaldeaBlackoutTravelQA.write_center(global,old)
      false
    end
  end
  def self.adapter_ready?(a)
    a && a.respond_to?(:verified_sha256) && a.verified_sha256==BLACKOUT_SHA &&
      a.respond_to?(:eligible?) && a.respond_to?(:register!)
  end
  def self.raw_ok?(mid,ev)
    row=SPECS[mid]
    return false unless row && ev && ev.id==row[0] && ev.name==row[1] &&
      [ev.x,ev.y]==row[3] && ev.pages.size==1
    p=ev.pages.first;c=p.condition;g=p.graphic
    p.trigger==0 && p.through==false && p.move_type==0 && p.direction_fix==true &&
      p.always_on_top==false && !c.switch1_valid && !c.switch2_valid &&
      !c.variable_valid && !c.self_switch_valid && g.character_name==GRAPHIC &&
      g.tile_id==0 && g.direction==row[6] && g.pattern==0 && g.opacity==255 &&
      g.character_hue==0 && g.blend_type==0 &&
      p.list.map{|cmd|[cmd.code,cmd.indent,cmd.parameters]}==[[355,0,[CALL]],[0,0,[]]]
  rescue StandardError,ScriptError
    false
  end
  # Conservative duplicate-service detection: no new nurse if a different
  # native/live nurse or known healing call already exists in this map.
  def self.other_nurse?(mid,event)
    row=SPECS[mid]
    return false if raw_ok?(mid,event)
    return true if event.id==row[0] || event.name.to_s.match?(/nurse|enfermeir/i)
    event.pages.any? do |p|
      p.graphic.character_name==GRAPHIC || p.list.any? do |c|
        [355,655].include?(c.code) && c.parameters.any?{|x|x.to_s.match?(/on_nurse|pbSetPokemonCenter|heal_party|pbHealAll/i)}
      end
    end
  rescue StandardError,ScriptError
    true
  end
  def self.map_ok?(mid,raw,role,live=nil)
    row=SPECS[mid]
    return false unless @ready && owned? && row && defined?(PaldeaIntegrated) &&
      PaldeaIntegrated.approved?(mid) && PaldeaIntegrated.zoom(mid)==1 &&
      raw.is_a?(RPG::Map) && [raw.width,raw.height]==row[2]
    return false unless role && (role.passages[385]&15)==0 &&
      role.priorities[385]==0 && role.terrain_tags[385]==0
    return false unless [row[3],row[4]].all?{|x,y|[0,1,2].map{|z|raw.data[x,y,z]}==[385,0,0]}
    return false unless row[7].all?{|n,a|e=raw.events[n]; e && [e.x,e.y,e.name]==a}
    if NATIVE.include?(mid)
      return false unless defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(mid)
    end
    return false if raw.events.values.any?{|e|other_nurse?(mid,e)}
    occupied=[row[3],row[4]]
    return false if raw.events.values.any?{|e|e.id!=row[0] && occupied.include?([e.x,e.y])}
    if live
      return false if live.events.values.any?{|e|other_nurse?(mid,e.instance_variable_get(:@event))}
      return false if live.events.values.any?{|e|e.id!=row[0] && occupied.include?([e.x,e.y])}
      e=live.events[row[0]]
      return false if e && (!raw_ok?(mid,e.instance_variable_get(:@event)) || [e.x,e.y]!=row[3])
    end
    return false if $game_map && $game_player && $game_map.map_id==mid &&
      [$game_player.x,$game_player.y]==row[3] && !raw.events[row[0]]
    true
  rescue StandardError,ScriptError
    false
  end
  def self.build(mid)
    row=SPECS.fetch(mid);e=RPG::Event.new(*row[3]);e.id=row[0];e.name=row[1]
    p=e.pages.fetch(0);g=p.graphic;c=p.condition
    g.character_name=GRAPHIC;g.tile_id=0;g.character_hue=0;g.blend_type=0
    g.direction=row[6];g.pattern=0;g.opacity=255
    p.move_type=0;p.direction_fix=true;p.always_on_top=false;p.through=false;p.trigger=0
    c.switch1_valid=false;c.switch2_valid=false;c.variable_valid=false;c.self_switch_valid=false
    p.list=[RPG::EventCommand.new(355,0,[CALL]),RPG::EventCommand.new(0,0,[])]
    raise "invalid nurse event" unless raw_ok?(mid,e)
    e
  end
  def self.add!(mid,raw,role,live=nil)
    return false unless map_ok?(mid,raw,role,live)
    id=SPECS.fetch(mid)[0];had_raw=raw.events.key?(id);had_live=live && live.events.key?(id)
    begin
      ev=raw.events[id] || build(mid)
      raw.events[id]=ev unless had_raw
      live.events[id]=Game_Event.new(mid,ev,live) if live && !had_live
      true
    rescue StandardError,ScriptError
      raw.events.delete(id) unless had_raw
      live.events.delete(id) if live && !had_live
      false
    end
  end
  def self.context?(mid,eid,event,global,player,map,avatar)
    row=SPECS[mid]
    @ready && owned? && row && adapter_ready?(@center) && eid==row[0] &&
      global && global.equal?($PokemonGlobal) && player && player.equal?($player) &&
      map && map.equal?($game_map) && map.map_id==mid && avatar &&
      avatar.equal?($game_player) && [avatar.x,avatar.y]==row[4] && avatar.direction==row[5] &&
      event && map.events[eid].equal?(event) && [event.x,event.y]==row[3] &&
      raw_ok?(mid,event.instance_variable_get(:@event))
  rescue StandardError,ScriptError
    false
  end
  def self.error_note(stage,e)
    # Avoid dumping any Pokémon, save content or arbitrary object inspection to logs.
    detail=e.is_a?(NoMethodError) ? " method=#{e.name}" : ""
    site=(e.backtrace || []).first.to_s.gsub(/[\r\n]/," ")[0,160]
    note("PALDEA_CENTER_ERROR stage=#{stage} class=#{e.class}#{detail} at=#{site}")
  rescue StandardError
    nil
  end
  def self.refuse(stage,result=:blocked)
    note("PALDEA_CENTER_STAGE_REFUSED #{stage} #{result}")
    result
  end
  # Current script runs in the main map Interpreter. Use that exact receiver,
  # whose private top-level native message routines are used by ordinary events.
  def self.dialog(event)
    i=$game_system && $game_system.map_interpreter
    return nil unless i && defined?(Interpreter) && i.is_a?(Interpreter) &&
      i.running? && i.get_character(0).equal?(event) &&
      i.respond_to?(:pbConfirmMessage,true) && i.respond_to?(:pbMessage,true)
    i
  rescue StandardError,ScriptError=>e
    error_note("dialog_receiver",e)
    nil
  end
  # Pure orchestration. Never records a center on refusal, invalid/moved
  # context, missing adapter contract or incomplete heal.
  def self.service(mid:,global:,party:,confirm:,still_here:,adapter:)
    stage=:initial_context
    row=SPECS[mid]
    return refuse(stage) unless row && adapter_ready?(adapter) && global && still_here.call
    candidate=[mid,*row[4],row[5]].freeze
    stage=:eligible_before
    return refuse(stage) unless adapter.eligible?(global,candidate)==true
    stage=:party
    team=party.call
    return refuse(stage) unless team.is_a?(Array) && !team.empty? &&
      team.all?{|m|m && m.respond_to?(:egg?) && m.respond_to?(:heal)}
    team=team.dup
    recipients=team.reject(&:egg?)
    return refuse(:no_recipients) if recipients.empty?
    stage=:confirmation
    return :declined unless confirm.call==true
    stage=:context_after_confirmation
    return refuse(stage) unless still_here.call
    stage=:eligible_after_confirmation
    return refuse(stage) unless adapter.eligible?(global,candidate)==true
    stage=:party_identity
    return refuse(stage) unless party.call.map(&:object_id)==team.map(&:object_id)
    stage=:native_heal
    recipients.each(&:heal)
    stage=:verify_heal
    healed=recipients.all? do |m|
      m.hp==m.totalhp && m.status==:NONE && m.moves.all?{|mv|mv.pp==mv.total_pp}
    end
    return refuse(stage,:heal_incomplete) unless healed
    stage=:context_before_register
    return refuse(stage,:healed_center_unrecorded) unless still_here.call
    stage=:eligible_before_register
    return refuse(stage,:healed_center_unrecorded) unless adapter.eligible?(global,candidate)==true
    stage=:register
    return refuse(stage,:healed_center_unrecorded) unless adapter.register!(global,candidate)==true
    note("PALDEA_CENTER_HEALED center=#{candidate.join(',')}")
    :healed
  rescue StandardError,ScriptError=>e
    error_note(stage,e)
    [:native_heal,:verify_heal].include?(stage) ? :heal_incomplete :
      ([:context_before_register,:eligible_before_register,:register].include?(stage) ? :healed_center_unrecorded : :blocked)
  end
  def self.action(eid,event)
    g,p,m,a=$PokemonGlobal,$player,$game_map,$game_player
    return refuse(:missing_map) unless m
    mid=m.map_id
    still=proc{context?(mid,eid,event,g,p,m,a)}
    return refuse(:action_context) unless still.call
    receiver=dialog(event)
    return refuse(:native_dialog_unavailable) unless receiver
    # Do not try a second native message if confirmation itself threw: it may
    # have left native message-window state inconsistent. Mark it explicitly.
    confirm_failed=false
    confirmation=proc do
      begin
        # Native pbMessageDisplay uses message.clone then gsub! (Section088:419/422).
        # Ruby clone preserves frozen state: dup before passing a string across this boundary.
        receiver.__send__(:pbConfirmMessage,"Bem-vindo ao Centro Pokemon! Quer que eu recupere sua equipe?".dup)
      rescue StandardError,ScriptError
        confirm_failed=true
        raise
      end
    end
    result=service(mid:mid,global:g,party:proc{p.party},confirm:confirmation,still_here:still,adapter:@center)
    return result if confirm_failed
    message=case result
      when :healed then "Sua equipe esta recuperada. Volte sempre!"
      when :declined then "Tudo bem. Estaremos aqui se precisar."
      when :healed_center_unrecorded then "Sua equipe foi recuperada, mas o local de retorno nao foi confirmado."
      else "O atendimento nao pode ser confirmado. Procure a enfermeira novamente."
    end
    # Do not show a message after the player or interpreter moved.
    if still.call && dialog(event).equal?(receiver)
      begin
        receiver.__send__(:pbMessage,message.dup)
      rescue StandardError,ScriptError=>e
        error_note("result_message_#{result}",e)
      end
    end
    result
  rescue StandardError,ScriptError=>e
    error_note("action",e)
    :blocked
  end
  module Cached
    def load_map(*a,**kw,&b)
      result=super
      if PaldeaFiveTownCentersQA.owned? && $map_factory && $map_factory.respond_to?(:maps)
        $map_factory.maps.each do |live|
          next unless live && PaldeaFiveTownCentersQA::SPECS.key?(live.map_id)
          PaldeaFiveTownCentersQA.note("PALDEA_CENTER_CACHED_REFUSED #{live.map_id}") unless
            PaldeaFiveTownCentersQA.add!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!(crypto,center_adapter: nil)
    return false unless owned? && adapter_ready?(center_adapter) &&
      defined?(PaldeaAndroidDisposableProfile) && defined?(Game) && defined?(EventHandlers)
    return true if @ready && @center.equal?(center_adapter)
    return false if @ready
    # All five maps are fail-closed as a small batch; no partial bind on pin divergence.
    PINS.each{|p,h|PaldeaAndroidDisposableProfile.verify!(p,h,crypto,32_000_000)}
    @center=center_adapter;@ready=true
    EventHandlers.add(:on_game_map_setup,:paldea_five_town_centers_qa,
      proc{|id,raw,role|note("PALDEA_CENTER_SETUP_REFUSED #{id}") if SPECS.key?(id) && !add!(id,raw,role)})
    Game.singleton_class.prepend(Cached) unless Game.singleton_class.ancestors.include?(Cached)
    true
  rescue StandardError,ScriptError=>e
    @ready=false;@center=nil;note("PALDEA_CENTER_BIND_REFUSED #{e.class}");false
  end
end
