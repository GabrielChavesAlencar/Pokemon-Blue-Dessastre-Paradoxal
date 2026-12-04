# A04n detached source QA. Do not import from Game.exe or register a campaign handler.
module PaldeaA04nNemonaExactOwner
  MAP=8012
  ACTOR=1
  TOUCH=2
  TYPE=:PALDEAN_SV_NEMONA
  CALLBACK="PaldeaNemonaFightNative.on_touch_battle".freeze
  KEY=:paldea_a04n_nemona_fixture_owner
  LAYERS=[:campaign,:story].freeze
  PAWMI=[:PAWMI,9,0,:STATIC,nil,[:THUNDERSHOCK],true,:ELECTRIC].freeze
  ROSTERS={
    FUECOCO:[:SPRIGATITO,8,0,:OVERGROW,nil,[:SCRATCH,:TAILWHIP,:LEAFAGE,:BITE].freeze,false,nil].freeze,
    QUAXLY:[:FUECOCO,8,0,:BLAZE,nil,[:TACKLE,:LEER,:EMBER,:ROUND].freeze,false,nil].freeze,
    SPRIGATITO:[:QUAXLY,8,0,:TORRENT,nil,[:POUND,:GROWL,:WATERGUN,:WORKUP].freeze,false,nil].freeze
  }.freeze
  PAWMI[5].freeze
  Attempt=Struct.new(:marker,:starter,:event,:used,keyword_init:true)
  Context=Struct.new(:map,:hero,:interpreter,:attempt,:trainer,:battle,:layers,keyword_init:true)

  def self.move?(args,actor_id,codes)
    return false unless args.length==2 && args[0]==actor_id
    route=args[1]
    route.repeat.equal?(false) && route.skippable.equal?(false) && route.list.map(&:code)==codes &&
      route.list.all? { |cmd| cmd.parameters==[] }
  end

  def self.owner?(map,hero,interpreter,event)
    return false unless map.map_id==MAP && event.id==TOUCH && event.trigger==1 &&
      map.events[TOUCH].equal?(event) && interpreter.running? && interpreter.get_self.equal?(event)
    actor=map.events[ACTOR]
    return false unless actor && actor.id==ACTOR && actor.character_name=="NPC_SV_Nemona" &&
      [actor.x,actor.y,actor.direction]==[28,3,8] && [hero.x,hero.y,hero.direction]==[28,2,2] &&
      [event.x,event.y]==[28,2]
    commands=event.list
    commands && commands.map(&:code)==[209,210,209,210,355,123,0] &&
      move?(commands[0].parameters,ACTOR,[4,4,19,0]) && commands[1].parameters==[] &&
      move?(commands[2].parameters,-1,[16,0]) && commands[3].parameters==[] &&
      commands[4].parameters==[CALLBACK] && commands[5].parameters==["A",0] && commands[6].parameters==[]
  rescue NoMethodError,TypeError
    false
  end

  def self.unchanged_roster?(trainer,starter)
    first=ROSTERS[starter]
    return false unless first && trainer.trainer_type==TYPE && trainer.name=="Nemona" &&
      trainer.version==0 && trainer.items==[:TERAORB] && trainer.party.length==2 &&
      trainer.party.all? { |p| p.hp>0 }
    trainer.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id),
                            p.terastal_able?,p.terastal_able? ? p.tera_type : nil] }==[first,PAWMI]
  rescue NoMethodError,TypeError
    false
  end

  def self.with_attempt(map:,hero:,interpreter:,attempt:,trainer:)
    old=Thread.current[KEY]
    return yield if !old && !(attempt.is_a?(Attempt) && attempt.marker==:a04n_detached_only &&
          attempt.used.equal?(false) && owner?(map,hero,interpreter,attempt.event) &&
          unchanged_roster?(trainer,attempt.starter))
    # Suppress any outer privilege during a nested callback; restore it on exit.
    Thread.current[KEY]=nil
    begin
      return yield if old
      attempt.used=true
      Thread.current[KEY]=Context.new(map:map,hero:hero,interpreter:interpreter,attempt:attempt,
                                     trainer:trainer,layers:[])
      yield
    ensure
      Thread.current[KEY]=old
    end
  end

  def self.fixed_roster?(layer,battle,args)
    c=Thread.current[KEY]
    return false unless c && LAYERS.include?(layer) && !c.layers.include?(layer) &&
      battle && (!c.battle || c.battle.equal?(battle)) && args.is_a?(Array) && args.length>=5
    t=c.trainer
    return false unless args[4].is_a?(Array) && args[4].length==1 && args[4].first.equal?(t) &&
      args[2].is_a?(Array) && args[2].length==2 &&
      args[2].zip(t.party).all? { |a,p| a.equal?(p) } &&
      owner?(c.map,c.hero,c.interpreter,c.attempt.event) && unchanged_roster?(t,c.attempt.starter)
    c.battle ||= battle
    c.layers << layer
    true
  end
end
