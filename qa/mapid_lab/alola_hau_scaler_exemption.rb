# Source-phase AP06e draft. Not installed, imported by a game, or activated.
module AlolaFirstHauRoster
  TYPE=:ALOLAN_USUM_HAU
  MATCH="alola:usum:route_01:first_hau"
  CALLBACK="BlueAlolaFirstHau.interact".freeze  # future owner key, not a live script
  EXPECTED={
    ROWLET:[0,[:POPPLIO,5,1,:TORRENT,nil,[:POUND,:WATERGUN,:GROWL]]],
    LITTEN:[1,[:ROWLET,5,0,:OVERGROW,nil,[:TACKLE,:LEAFAGE,:GROWL]]],
    POPPLIO:[2,[:LITTEN,5,0,:BLAZE,nil,[:SCRATCH,:EMBER,:GROWL]]]
  }.freeze
  LAYERS=[:campaign,:story].freeze
  STATE_KEY=:blue_alola_first_hau_roster_attempt
  # Process/attempt-local only; no game variable, badge or mode selection.
  Attempt=Struct.new(:match,:edition,:starter,:status,:receipt,:accepted,:owner_event,:used,
                     keyword_init:true)
  Context=Struct.new(:map,:player,:interpreter,:event,:attempt,:trainer,:battle,:layers,
                     keyword_init:true)

  def self.actor_owned?(map, player, interpreter, event)
    return false unless map && map.map_id==6010 && event && event.id==2
    return false unless map.events[2].equal?(event) && interpreter.running? &&
                        interpreter.get_self.equal?(event)
    return false unless [player.x,player.y]==[7,5] && [event.x,event.y]==[8,5] &&
                        event.character_name=="NPC_USUM_Hau" && event.trigger==0
    cmd=event.list
    cmd && cmd.map(&:code)==[355,0] && cmd.first.parameters==[CALLBACK] && cmd.last.parameters==[]
  rescue NoMethodError,TypeError
    false
  end

  def self.exact_trainer?(trainer,starter)
    requested=EXPECTED[starter]
    return false unless requested && trainer && trainer.trainer_type==TYPE &&
      trainer.name=="Hau" && trainer.version==requested[0] && trainer.party.length==1
    p=trainer.party.first
    p && p.hp>0 && [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)]==requested[1]
  rescue NoMethodError,TypeError
    false
  end

  # Authorized adapter must create Attempt from the actual Alola starter and
  # receipt state, not here. A valid attempt may construct exactly one battle.
  # Invalid cases yield to unchanged normal rules rather than turning them off.
  def self.with_attempt(map:, player:, interpreter:, event:, attempt:, trainer:)
    previous=Thread.current[STATE_KEY]
    if previous
      Thread.current[STATE_KEY]=nil
      begin
        return yield
      ensure
        Thread.current[STATE_KEY]=previous
      end
    end
    return yield unless attempt.is_a?(Attempt) && attempt.match==MATCH &&
      [:ULTRA_SUN,:ULTRA_MOON].include?(attempt.edition) && attempt.status==:first_rival_pending &&
      attempt.receipt.nil? && attempt.accepted.equal?(true) && attempt.used.equal?(false) &&
      attempt.owner_event.equal?(event) && actor_owned?(map,player,interpreter,event) &&
      exact_trainer?(trainer,attempt.starter)
    attempt.used=true
    Thread.current[STATE_KEY]=Context.new(map:map,player:player,interpreter:interpreter,event:event,
      attempt:attempt,trainer:trainer,layers:[])
    begin
      yield
    ensure
      Thread.current[STATE_KEY]=previous
    end
  end

  def self.keep_fixed?(layer,battle,args)
    ctx=Thread.current[STATE_KEY]
    return false unless ctx && LAYERS.include?(layer) && !ctx.layers.include?(layer) &&
      battle && (!ctx.battle || ctx.battle.equal?(battle)) && args.is_a?(Array) &&
      args.length>=5 && args[4].is_a?(Array) && args[4].length==1 &&
      args[4][0].equal?(ctx.trainer) && args[2].is_a?(Array) &&
      args[2].length==1 && args[2][0].equal?(ctx.trainer.party[0]) &&
      ctx.attempt.receipt.nil? && ctx.attempt.status==:first_rival_pending &&
      actor_owned?(ctx.map,ctx.player,ctx.interpreter,ctx.event) &&
      exact_trainer?(ctx.trainer,ctx.attempt.starter)
    ctx.battle ||= battle
    ctx.layers << layer
    true
  end
end
