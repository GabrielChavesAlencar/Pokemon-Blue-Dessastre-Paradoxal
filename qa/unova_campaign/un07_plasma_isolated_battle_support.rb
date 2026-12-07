# Only loaded in disposable tests; no changes to global campaign battle data.
module BlueUnovaUN07PlasmaBattleQA
  QA=BlueMapIDComposedQA
  TYPE=[:UNOVA_QA_KANTO_UN07_PLASMA_0,:UNOVA_QA_KANTO_UN07_PLASMA_1].freeze
  def self.spec(id); DATA.fetch(id); end
  def self.local_mark(id); "#{REGION_SOURCE}_PLASMA_#{id.to_s.upcase}_DEFEATED"; end
  def self.team(id)
    rows=spec(id)
    t=NPCTrainer.new("Equipe Plasma",TYPE.fetch(rows.first[2]))
    t.instance_variable_set(:@un07_roster_key,id)
    t.party.replace(rows.map do |species,level,gender,ability,item,moves|
      p=Pokemon.new(species,level)
      p.gender=gender
      p.ability=ability
      p.item=item if item
      p.moves.replace(moves.map { |m| Pokemon::Move.new(m) })
      p
    end)
    t
  end
  def self.rows(t)
    t.party.map { |p| [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)] }
  end
  def self.fight(id)
    data=ACTORS[id]
    return false if @busy || !data || $DEBUG || !$game_map || $game_map.map_id!=MAP ||
      !$game_player || [$game_player.x,$game_player.y]!=data.first || $game_player.direction!=8 ||
      !$player || $player.able_pokemon_count<1
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    flags=state.fetch("field_events")
    list=flags.fetch("UNOVA",[])
    milestone=local_mark(id)
    return false if list.include?(milestone)
    @busy=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(team(id))==1
      flags["UNOVA"]=list+[milestone]
      true
    ensure
      @busy=false
    end
  end
  def self.setup_battles
    TYPE.each_with_index { |key,i| GameData::TrainerType.register({id:key,real_name:"Equipe Plasma QA",
       gender:i,base_money:0,skill_level:32}) }
    DATA.each { |name,expected| QA.require!(rows(team(name))==expected,"exact BW1 party #{name} did not compile") }
    kind=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @turns=(@turns || 0)+1
        raise "Plasma battle stalled" if @turns>18
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new { define_method(:create_battle_scene){kind.new} })
    $un07_plasma_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        t=args.fetch(0)
        key=t.instance_variable_get(:@un07_roster_key)
        e=BlueUnovaUN07PlasmaBattleQA
        raise "wrong BW1 Plasma trainer" unless key && t.name=="Equipe Plasma" && e.rows(t)==e.spec(key)
        result=super
        $un07_plasma_results<<[key,result]
        result
      end
    end)
  end
  def self.face(id)
    at,event=ACTORS.fetch(id)
    QA.path_to(at).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(event).starting,"Plasma actor #{id} did not activate")
    it=QA.start_interpreter(event)
    max=System.uptime+120
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Plasma battle unexpectedly transferred")
      Graphics.update if it.running?
    end
  end
  def self.weak
    mon=Pokemon.new(:MAGIKARP,2)
    mon.hp=1
    mon.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([mon])
  end
  def self.win(id)
    mon=Pokemon.new(:MEWTWO,92)
    mon.moves.replace([Pokemon::Move.new(:AURASPHERE)])
    $player.party.replace([mon])
    face(id)
    state=BlueUnovaFennelCut.regional_state
    QA.require!($un07_plasma_results.last==[id,1] &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(local_mark(id)),"real Plasma victory missing")
  end
end
