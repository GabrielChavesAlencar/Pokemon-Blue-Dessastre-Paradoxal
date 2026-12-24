# frozen_string_literal: true
# INACTIVE V4: mutable message arguments at native Interpreter boundary. No automatic registration, loading, file or save writes.
# The exact PaldeaBlackoutTravelQA SHA has been reviewed; confirm physical preimages before binding.
module PaldeaGlaseadoCenterQA
  MAP = 8040
  EVENT = 9890
  NAME = "Paldea: Glaseado outdoor Pokemon Center nurse [QA]"
  GRAPHIC = "NPC_SV_Nurse"
  SEAT = [64,31].freeze
  FRONT = [64,30].freeze
  DIR = 2
  DIMS = [165,56].freeze
  CALL = "PaldeaGlaseadoCenterQA.action(@event_id,get_character(0))"
  BLACKOUT_SHA = "b43ef6b771be7d018bae48f0a360a5207f430868b742609abf5d44e85804e706"
  PINS = {
    "Data/blue-paldea-campaign-android/Map8040.rxdata" => "e2dcbe69fc7402c0edd194edaf8c842bf3827834e3b0d8c0eaf561b8a933358c",
    "Data/blue-paldea-campaign-android/Role8040.rxdata" => "7e8c5ec0e5d34b5a9c2fe35a2a44f7e0f67f6f86682fd4c73faba0d286708039",
    "Data/blue-paldea-integrated-qa/Mapas.rb" => "17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkLagoGlaseadoP37QA.rb" => "068db11352c27f51f9fb391d56b2ba012f321636ca9ef87a03580fc8b3ff9cf5",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb" => "e295ceca0d3a7bc079693af2b665cc1e10411e774781cc028070b6bcecef2698",
    "Data/blue-paldea-integrated-qa/PaldeaBlackoutTravelQA.rb" => BLACKOUT_SHA,
    "Graphics/Characters/NPC_SV_Nurse.png" => "4366424b12c83383fcbb63eaaaf39e54332145d717c8006b4735fb87f27c97e6"
  }.freeze
  # Reviewed exact QA Rev5 source, SHA b43ef6...: good? checks MapDims;
  # native_center reads 4 fields; write_center only writes those same 4 fields.
  # Explicitly supply VerifiedCenterAdapter.new to bind! after physical pin checks.
  # No modification to blackout's battle hooks, fee, transfer, fallback or Los Platos.
  class VerifiedCenterAdapter
    def verified_sha256
      BLACKOUT_SHA
    end
    def eligible?(global,candidate)
      return false unless PaldeaGlaseadoCenterQA.owned? && global && global.equal?($PokemonGlobal)
      return false unless defined?(PaldeaBlackoutTravelQA) && candidate==[MAP,*FRONT,DIR]
      unless PaldeaBlackoutTravelQA.owned?
        PaldeaGlaseadoCenterQA.note("GLASEADO_CENTER_ADAPTER_REFUSED blackout_owned")
        return false
      end
      unless PaldeaBlackoutTravelQA.good?(candidate)
        dims = if defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(MAP)
          BluePocoPaldeaNative.dimensions(MAP)
        elsif defined?(MapFactoryHelper)
          MapFactoryHelper.getMapDims(MAP)
        end
        dims = nil unless dims.is_a?(Array) && dims.length==2 && dims.all?{|v|v.is_a?(Integer)}
        PaldeaGlaseadoCenterQA.note("GLASEADO_CENTER_ADAPTER_REFUSED blackout_good dims=#{dims.inspect}")
        return false
      end
      true
    rescue StandardError,ScriptError=>e
      PaldeaGlaseadoCenterQA.error_note("adapter_eligible",e)
      false
    end
    def register!(global,candidate)
      return false unless eligible?(global,candidate)
      old=PaldeaBlackoutTravelQA.native_center(global).dup
      begin
        PaldeaBlackoutTravelQA.write_center(global,candidate)
        return true if PaldeaBlackoutTravelQA.native_center(global)==candidate
      rescue StandardError,ScriptError=>e
        PaldeaGlaseadoCenterQA.error_note("adapter_register",e)
      end
      # Restore the pre-service center receipt on failure, not any save/file.
      PaldeaBlackoutTravelQA.write_center(global,old)
      PaldeaGlaseadoCenterQA.note("GLASEADO_CENTER_ADAPTER_RESTORE #{PaldeaBlackoutTravelQA.native_center(global)==old}")
      false
    rescue StandardError,ScriptError=>e
      PaldeaGlaseadoCenterQA.error_note("adapter_restore_or_read",e)
      false
    end
  end
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX == "Paldea02-20261219-8f61-"
  end
  def self.note(message)
    Paldea02.note(message) if defined?(Paldea02)
  rescue StandardError
    nil
  end
  def self.adapter_ready?(a)
    a && a.respond_to?(:verified_sha256) && a.verified_sha256==BLACKOUT_SHA &&
      a.respond_to?(:eligible?) && a.respond_to?(:register!)
  end
  def self.raw_event_ok?(ev)
    return false unless ev && ev.id==EVENT && ev.name==NAME && [ev.x,ev.y]==SEAT && ev.pages.size==1
    p=ev.pages[0]
    c=p.condition
    g=p.graphic
    p.trigger==0 && p.through==false && p.move_type==0 && p.direction_fix==true &&
      p.always_on_top==false && !c.switch1_valid && !c.switch2_valid &&
      !c.variable_valid && !c.self_switch_valid &&
      g.character_name==GRAPHIC && g.tile_id==0 && g.direction==8 &&
      g.pattern==0 && g.opacity==255 && g.character_hue==0 && g.blend_type==0 &&
      p.list.map{|cmd|[cmd.code,cmd.indent,cmd.parameters]}==[[355,0,[CALL]],[0,0,[]]]
  rescue StandardError
    false
  end
  def self.map_ok?(id,raw,role,live=nil)
    return false unless @ready && owned? && id==MAP && defined?(PaldeaIntegrated) &&
      PaldeaIntegrated.approved?(id) && PaldeaIntegrated.zoom(id)==1 &&
      raw.is_a?(RPG::Map) && [raw.width,raw.height]==DIMS
    return false unless role && (role.passages[385]&15)==0 &&
      role.priorities[385]==0 && role.terrain_tags[385]==0
    return false unless [SEAT,FRONT].all?{|x,y|[0,1,2].map{|z|raw.data[x,y,z]}==[385,0,0]}
    return false unless raw.events[1] && [raw.events[1].x,raw.events[1].y]==[61,36] &&
      raw.events[1].name=="Paldea: Glaseado gym entrance [QA]"
    return false if raw.events[EVENT] && !raw_event_ok?(raw.events[EVENT])
    return false if raw.events.values.any?{|e|e.id!=EVENT && [SEAT,FRONT].include?([e.x,e.y])}
    if live
      return false if live.events.values.any?{|e|e.id!=EVENT && [SEAT,FRONT].include?([e.x,e.y])}
      e=live.events[EVENT]
      return false if e && (!raw_event_ok?(e.instance_variable_get(:@event)) || [e.x,e.y]!=SEAT)
    end
    # Never create an NPC on the player's current square.
    return false if $game_map && $game_player && $game_map.map_id==MAP &&
      [$game_player.x,$game_player.y]==SEAT && !raw.events[EVENT]
    true
  rescue StandardError,ScriptError
    false
  end
  def self.build_event
    e=RPG::Event.new(*SEAT)
    e.id=EVENT
    e.name=NAME
    p=e.pages.fetch(0)
    p.graphic.character_name=GRAPHIC
    p.graphic.tile_id=0
    p.graphic.character_hue=0
    p.graphic.blend_type=0
    p.graphic.direction=8
    p.graphic.pattern=0
    p.graphic.opacity=255
    p.move_type=0
    p.direction_fix=true
    p.always_on_top=false
    p.condition.switch1_valid=false
    p.condition.switch2_valid=false
    p.condition.variable_valid=false
    p.condition.self_switch_valid=false
    p.through=false
    p.trigger=0
    p.list=[RPG::EventCommand.new(355,0,[CALL]),RPG::EventCommand.new(0,0,[])]
    raise "invalid nurse event" unless raw_event_ok?(e)
    e
  end
  def self.add!(id,raw,role,live=nil)
    return false unless map_ok?(id,raw,role,live)
    had_raw=raw.events.key?(EVENT)
    had_live=live && live.events.key?(EVENT)
    begin
      ev=raw.events[EVENT] || build_event
      raw.events[EVENT]=ev unless had_raw
      live.events[EVENT]=Game_Event.new(id,ev,live) if live && !had_live
      true
    rescue StandardError,ScriptError
      raw.events.delete(EVENT) unless had_raw
      live.events.delete(EVENT) if live && !had_live
      false
    end
  end
  def self.context?(eid,event,global,player,map,avatar)
    @ready && owned? && adapter_ready?(@center) && eid==EVENT &&
      global && global.equal?($PokemonGlobal) && player && player.equal?($player) &&
      map && map.equal?($game_map) && map.map_id==MAP &&
      avatar && avatar.equal?($game_player) && [avatar.x,avatar.y]==FRONT &&
      avatar.direction==DIR && event && map.events[EVENT].equal?(event) &&
      [event.x,event.y]==SEAT && raw_event_ok?(event.instance_variable_get(:@event))
  rescue StandardError
    false
  end
  def self.error_note(stage,e)
    # Avoid dumping any Pokémon, save content or arbitrary object inspection to logs.
    detail=e.is_a?(NoMethodError) ? " method=#{e.name}" : ""
    site=(e.backtrace || []).first.to_s.gsub(/[\r\n]/," ")[0,160]
    note("GLASEADO_CENTER_ERROR stage=#{stage} class=#{e.class}#{detail} at=#{site}")
  rescue StandardError
    nil
  end
  def self.refuse(stage,result=:blocked)
    note("GLASEADO_CENTER_STAGE_REFUSED #{stage} #{result}")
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
  def self.service(global:,party:,confirm:,still_here:,adapter:)
    stage=:initial_context
    return refuse(stage) unless adapter_ready?(adapter) && global && still_here.call
    candidate=[MAP,*FRONT,DIR].freeze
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
    note("GLASEADO_CENTER_HEALED center=#{candidate.join(',')}")
    :healed
  rescue StandardError,ScriptError=>e
    error_note(stage,e)
    [:native_heal,:verify_heal].include?(stage) ? :heal_incomplete :
      ([:context_before_register,:eligible_before_register,:register].include?(stage) ? :healed_center_unrecorded : :blocked)
  end
  def self.action(eid,event)
    g,p,m,a=$PokemonGlobal,$player,$game_map,$game_player
    still=proc{context?(eid,event,g,p,m,a)}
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
        receiver.__send__(:pbConfirmMessage,"Bem-vindo ao Centro Pokemon de Glaseado! Quer que eu recupere sua equipe?".dup)
      rescue StandardError,ScriptError
        confirm_failed=true
        raise
      end
    end
    result=service(global:g,party:proc{p.party},confirm:confirmation,still_here:still,adapter:@center)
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
    def load_map(*args,**kw,&block)
      result=super
      if PaldeaGlaseadoCenterQA.owned? && $map_factory && $map_factory.respond_to?(:maps)
        $map_factory.maps.each do |live|
          next unless live && live.map_id==PaldeaGlaseadoCenterQA::MAP
          ok=PaldeaGlaseadoCenterQA.add!(live.map_id,live.instance_variable_get(:@map),live,live)
          PaldeaGlaseadoCenterQA.note("GLASEADO_CENTER_CACHED_REFUSED") unless ok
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
    PINS.each{|path,sha|PaldeaAndroidDisposableProfile.verify!(path,sha,crypto,32_000_000)}
    @center=center_adapter
    @ready=true
    EventHandlers.add(:on_game_map_setup,:paldea_glaseado_center_qa,
      proc{|id,raw,role|note("GLASEADO_CENTER_SETUP_REFUSED") if id==MAP && !add!(id,raw,role)})
    Game.singleton_class.prepend(Cached) unless Game.singleton_class.ancestors.include?(Cached)
    true
  rescue StandardError,ScriptError=>e
    @ready=false
    @center=nil
    note("GLASEADO_CENTER_BIND_REFUSED #{e.class}")
    false
  end
end
