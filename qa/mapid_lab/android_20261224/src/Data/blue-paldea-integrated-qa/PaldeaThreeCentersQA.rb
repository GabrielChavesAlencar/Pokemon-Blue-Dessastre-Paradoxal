# frozen_string_literal: true
# INACTIVE QA candidate. Explicit binding only after physical preimages are verified.
# Does not alter Glaseado, Los Platos, blackout, graphics, terrain, saves or other regions.
module PaldeaThreeCentersQA
  GRAPHIC="NPC_SV_Nurse"
  CALL="PaldeaThreeCentersQA.action(@event_id,get_character(0))"
  BLACKOUT_SHA="b43ef6b771be7d018bae48f0a360a5207f430868b742609abf5d44e85804e706"
  # eid, name, dimensions, seat, front, player-facing, native NPC-facing, invariant anchors
  SPECS={
    8026=>[9891,"Paldea: North3 outdoor Pokemon Center nurse [QA]",[48,43],[27,35],[26,35],6,4,
      {1=>[27,12,"Paldea: Starfall ruchbah guard [QA]"],2=>[25,11,"Paldea: Starfall ruchbah camp_door [QA]"],139=>[26,39,"Paldea: 8026 > 8040"]}],
    8039=>[9892,"Paldea: Dalizapa outdoor Pokemon Center nurse [QA]",[68,44],[41,27],[40,27],6,4,
      {133=>[0,34,"Paldea: 8039 > 8020"],134=>[33,14,"Paldea: 8039 > 8040"]}],
    8009=>[9893,"Paldea: Medali west outdoor Pokemon Center nurse [QA]",[196,58],[20,34],[20,35],8,2,
      {1=>[29,40,"Paldea: Medali gym door [QA]"],17=>[25,57,"Paldea: Medali south road [QA]"]}]
  }.freeze
  PINS={
    "Data/blue-paldea-integrated-qa/PaldeaBlackoutTravelQA.rb"=>BLACKOUT_SHA,
    "Graphics/Characters/NPC_SV_Nurse.png"=>"4366424b12c83383fcbb63eaaaf39e54332145d717c8006b4735fb87f27c97e6",
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8",
    "Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR110LoteAtestadoQA.rb"=>"fb1a99778072e4b638d4abb6b907126449f430babb6fcad5ec285311e464df30",
    "Data/blue-paldea-l5-expansion-qa/PaldeaL5ExpansionQA.rb"=>"11374cec852f2c3ee7f1877f7595fd9163ae86802c8203829838d5c363b872cd",
    "Data/blue-paldea-campaign-android/Map8026.rxdata"=>"ffc76ce0a127e451b291e1c5ecd2d89b9b980e58f25087ce2cee018cd87e8117",
    "Data/blue-paldea-campaign-android/Role8026.rxdata"=>"7cf3871344d332caa7a1fb778aa2867e7091de521e813db00e7f1c7c16d982e4",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkRuchbah8026QA.rb"=>"02c4399b00d6e2834a91109a504a50b444a9e5355c8f5be9ecc233b50ad9ad97",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasNorte3SnowP28QA.rb"=>"88b31bdd5aa9072628334619362fd3ccd008939416bcfc088285f62214a1b86e",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasSixMapsFromFinalPdfQA.rb"=>"0d949be46c3fed1cceea89daf3d9ab63af394400df72632322b35d51051c6fc2",
    "Data/blue-paldea-integrated-qa/PaldeaNorte3Bridge15QA.rb"=>"4eed3cb9b745603d9acd4d2fac2f0ed00e0acd121e0ce952c2d3ea1699b0a307",
    "Data/blue-paldea-campaign-android/Map8039.rxdata"=>"849b43717442164f1d91509dbb837301c2f4eb7a41b16d4702b909e16a88278b",
    "Data/blue-paldea-campaign-android/Role8039.rxdata"=>"057aca5b22d652eabe9f7ef0d94852bb931e8dd17e5befcaab0c48e28560177b",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkDalizapa8039QA.rb"=>"cdf80562a43798ed19bacc98e9fee20a37596082b585ce6dea2e1564040d23b5",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP36Map8039QA.rb"=>"9c583b66c31c773626c3dbbb208b9eb70cbc5b1f03e6e41e52604f911764cc45",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP36Map8039CentroFinoQA.rb"=>"219ffa538d94e694c9f2fef4755773bd8cee4b5c736346c1bf094dd7293608ab",
    "Data/blue-paldea-campaign-android/Map8009.rxdata"=>"bd847a29f8c1b398d4b6b5ca1caa0778ca464e92ffd5d0f43962301203ecb521",
    "Data/blue-paldea-campaign-android/Role8009.rxdata"=>"5a2f2c584c50938026eb415ea09a3b9ad2e10c2e19a0c5f887dd3649788510e5",
    "Data/blue-paldea-integrated-qa/PaldeaOpenMedali8009QA.rb"=>"4995acfe467b471fc1afbf3857ef1f07c84c5340805e880da2e27534609fc6f1",
    "Data/blue-paldea-integrated-qa/PaldeaOpenMedaliRearAndHallP11QA.rb"=>"bcc043b81c37c7e81d4452f7082a10a4c6ad30654dfa1c54db5ccc30fa7e79ee",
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
      row && candidate==[candidate[0],*row[4],row[5]] && PaldeaThreeCentersQA.owned? &&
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
    # Require bridge runtime footprint intact without claiming nurse modifies it.
    if mid==8026
      return false unless defined?(PaldeaNorte3Bridge15QA) &&
        PaldeaNorte3Bridge15QA::PATH.all?{|x,y|[0,1,2].map{|z|raw.data[x,y,z]}==[385,0,0]} &&
        !PaldeaNorte3Bridge15QA::PATH.include?(row[3])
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
      if PaldeaThreeCentersQA.owned? && $map_factory && $map_factory.respond_to?(:maps)
        $map_factory.maps.each do |live|
          next unless live && PaldeaThreeCentersQA::SPECS.key?(live.map_id)
          PaldeaThreeCentersQA.note("PALDEA_CENTER_CACHED_REFUSED #{live.map_id}") unless
            PaldeaThreeCentersQA.add!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    # All 3 maps are fail-closed as a small batch; no partial bind on pin divergence.
    PINS.each{|p,h|PaldeaAndroidDisposableProfile.verify!(p,h,crypto,32_000_000)}
    @center=center_adapter;@ready=true
    EventHandlers.add(:on_game_map_setup,:paldea_three_centers_qa,
      proc{|id,raw,role|note("PALDEA_CENTER_SETUP_REFUSED #{id}") if SPECS.key?(id) && !add!(id,raw,role)})
    Game.singleton_class.prepend(Cached) unless Game.singleton_class.ancestors.include?(Cached)
    true
  rescue StandardError,ScriptError=>e
    @ready=false;@center=nil;note("PALDEA_CENTER_BIND_REFUSED #{e.class}");false
  end
end
