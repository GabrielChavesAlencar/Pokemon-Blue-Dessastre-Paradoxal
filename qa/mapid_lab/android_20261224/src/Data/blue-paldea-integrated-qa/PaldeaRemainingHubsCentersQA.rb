# frozen_string_literal: true
# INACTIVE QA candidate. Explicit binding only after physical preimages are verified.
# Does not alter Los Platos or prior nine prepared centers, blackout, graphics, terrain, saves or other regions.
module PaldeaRemainingHubsCentersQA
  GRAPHIC="NPC_SV_Nurse"
  CALL="PaldeaRemainingHubsCentersQA.action(@event_id,get_character(0))"
  BLACKOUT_SHA="b43ef6b771be7d018bae48f0a360a5207f430868b742609abf5d44e85804e706"
  # eid, name, dimensions, seat, front, player-facing, native NPC-facing, invariant anchors
  SPECS={
    8007=>[9899,"Paldea: Porto Marinada outdoor Pokemon Center nurse [QA]",[54,65],[45,19],[44,19],6,4,
      {4=>[53,16,"Paldea: Porto Marinada road to Asado [QA]"]}],
    8008=>[9900,"Paldea: Zapapico west outdoor Pokemon Center nurse [QA]",[56,53],[18,22],[17,22],6,4,
      {119=>[55,27,"Paldea: 8008 > 8023"],120=>[0,21,"Paldea: 8008 > 8038"]}],
    8010=>[9901,"Paldea: Alfornada outdoor Pokemon Center nurse [QA]",[113,56],[21,24],[21,25],8,2,
      {1=>[44,25,"Paldea: Alfornada gym reception door [QA]"],129=>[0,26,"Paldea: 8010 > 8017"]}],
    8011=>[9902,"Paldea: Montenevera outdoor Pokemon Center nurse [QA]",[96,53],[22,24],[22,25],8,2,
      {1=>[20,24,"Paldea: Montenevera gym door [QA]"],137=>[8,0,"Paldea: 8011 > 8040"]}],
    8018=>[9903,"Paldea: West1 north outdoor Pokemon Center nurse [QA]",[143,81],[48,14],[47,14],6,4,
      {1=>[101,62,"Paldea: West Province One road to Cortondo [QA]"],2=>[46,5,"Paldea: West Province One trail to Cascarrafa [QA]"]}]
  }.freeze
  NATIVE=[8007,8018].freeze
  NATIVE_VIRTUAL={8007=>303,8018=>304}.freeze
  PINS={
    "Data/blue-paldea-integrated-qa/PaldeaBlackoutTravelQA.rb"=>BLACKOUT_SHA,
    "Graphics/Characters/NPC_SV_Nurse.png"=>"4366424b12c83383fcbb63eaaaf39e54332145d717c8006b4735fb87f27c97e6",
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8",
    "Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR110LoteAtestadoQA.rb"=>"fb1a99778072e4b638d4abb6b907126449f430babb6fcad5ec285311e464df30",
    "Data/blue-paldea-l5-expansion-qa/PaldeaL5ExpansionQA.rb"=>"11374cec852f2c3ee7f1877f7595fd9163ae86802c8203829838d5c363b872cd",
    "Data/blue-paldea-opening/Pins.txt"=>"9cd8f74fcf399b0e60d117ab740cf7df9ad980a38f67f4073573c18a2f415520",
    "Data/blue-paldea-opening/NativePort.rb"=>"c17b69ace870e1bc9d3179b5d7d4298750648588c103009db16d31878cdc2fdc",
    "Data/blue-paldea-opening/Raster.rb"=>"97476d38a3eec9616bcc77a9c3518d2eb948246ab8b659789bf0c130dc9d439a",
    "Data/blue-paldea-opening/DonorTilesets.rxdata"=>"1f0bc9ba60c716ebcfe183f43a86b3bc2ac6d8c4aad25046ac5a2265f650fdc5",
    "Data/blue-paldea-integrated-qa/PaldeaWestRoadSignActionQA.rb"=>"c1922b8c97ea1260c498293e2b02af602bc12cd9051f2199af9265f7876f6eb9",
    "Data/blue-paldea-opening/Map8007.rxdata"=>"3484d0db2956a9a5bb94d9ff04ce0982e7126f6df0815cad0c545dda34131a4f",
    "Data/blue-paldea-campaign-android/Map8008.rxdata"=>"51c7f7ccda470a39f7e3f557f2df84dffeb9ae1a5010713ac3c4fab3f6b8bc00",
    "Data/blue-paldea-campaign-android/Role8008.rxdata"=>"72ee77d28181aa81acf790b47ca8e4d39960d32e9e0c3e358d4b9bfbbbfcb698",
    "Data/blue-paldea-campaign-android/Map8010.rxdata"=>"e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef",
    "Data/blue-paldea-campaign-android/Role8010.rxdata"=>"b6995123a2a6945500cdadf4733bc335cc28f5c55b233ba098ab26609c66bf97",
    "Data/blue-paldea-campaign-android/Map8011.rxdata"=>"d3a122b62c8cc9bfecdf35ea3f56183117d63f87647c103cc0df3a6612ce3f22",
    "Data/blue-paldea-campaign-android/Role8011.rxdata"=>"56f4baea5abfa8a638785733f20938b8b3a9e66c36e1355f40cc4589eff94362",
    "Data/blue-paldea-opening/Map8018.rxdata"=>"154aa0166136e6bc784656ff73c87f991c13f12e42605e0ccfee0d7e887f01c7",
    "Data/blue-paldea-integrated-qa/PaldeaOpenPortoSul8007QA.rb"=>"0247ed3bd35ef9ff4d5df8f9a3a2252381f89b1e71cf746bd728839a88fe773e",
    "Data/blue-paldea-integrated-qa/PaldeaOpenPortoSouthQuay45P09QA.rb"=>"d02e2e48dbef941290d9fd88a64e323b9bdeee210f08e78ac6303c4b25bb129a",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkZapapico8008QA.rb"=>"97564b2d0c9a630eda7f2a0276bc747a5369531f2dff5c3a915cf05cba2b6a86",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008QA.rb"=>"51f93a6f8b4f63c2c1da7102f9772162a386d7c70e69aecf39d0c185b652e262",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008CentroFinoQA.rb"=>"7f0468e7c010e7fd934333a3b1e21802c10b659cc21706611a396401df768215",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008CentroCopaQA.rb"=>"1fc394c4dc60fd4524a8abbe27b9ea66a9b8ded2147d38fa52d48efdcc08cd13",
    "Data/blue-paldea-integrated-qa/PaldeaOpenAlfornada8010QA.rb"=>"aa5f7121656576d32ca6c5d81674347b73df8e9629399763b793bce7cc6c43a8",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasAlfornadaHallAndCourtP12QA.rb"=>"7c4b8ce38c57ee224d76c22330c3d952dd980e591154c457ee8940a4e2a7e39f",
    "Data/blue-paldea-integrated-qa/ContinuarMontenevera.rb"=>"28a31619d70a9feb87983bb828b9946930299f4c6ccf9b2fc7b40d7b2030aa7c",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkWestOneQA.rb"=>"d7b6ffb7a8061873091adcf75c578865b68aaf54154a7d894bc7ab240ecf0bf6",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasWestOneDryTerraceP20QA.rb"=>"8561ab52cc4c3f277db7455e12ff31a25e6f8852eeccf430eaf26ac331a4d3fd",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasSixMapsFromFinalPdfQA.rb"=>"0d949be46c3fed1cceea89daf3d9ab63af394400df72632322b35d51051c6fc2",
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
      row && candidate==[candidate[0],*row[4],row[5]] && PaldeaRemainingHubsCentersQA.owned? &&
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
      role_id=role.respond_to?(:tileset_id) ? role.tileset_id : (role.respond_to?(:id) ? role.id : nil)
      return false unless raw.tileset_id==NATIVE_VIRTUAL[mid] && role_id==NATIVE_VIRTUAL[mid] &&
        role.tileset_name=="PaldeaApprovedGeometry#{mid}"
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
      if PaldeaRemainingHubsCentersQA.owned? && $map_factory && $map_factory.respond_to?(:maps)
        $map_factory.maps.each do |live|
          next unless live && PaldeaRemainingHubsCentersQA::SPECS.key?(live.map_id)
          PaldeaRemainingHubsCentersQA.note("PALDEA_CENTER_CACHED_REFUSED #{live.map_id}") unless
            PaldeaRemainingHubsCentersQA.add!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_remaining_hubs_centers_qa,
      proc{|id,raw,role|note("PALDEA_CENTER_SETUP_REFUSED #{id}") if SPECS.key?(id) && !add!(id,raw,role)})
    Game.singleton_class.prepend(Cached) unless Game.singleton_class.ancestors.include?(Cached)
    true
  rescue StandardError,ScriptError=>e
    @ready=false;@center=nil;note("PALDEA_CENTER_BIND_REFUSED #{e.class}");false
  end
end
