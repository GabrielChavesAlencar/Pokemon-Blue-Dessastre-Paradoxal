# frozen_string_literal: true
# Candidate instrumentation. The real trainer battle and item pickup still run.
require_relative "alola_primary_v01_school_story"
require_relative "alola_primary_v01_school_entry_native"

module AlolaPrimaryV01SchoolStoryProbe
  S=BlueAlolaV01School
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_SCHOOL_STORY_BATTLES_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SCHOOL_STORY_REOPEN_OK"
  class << self
    attr_accessor :role,:wanted_roster,:source_teams,:native_teams,:chat,:items,:last_end
  end

  module SchoolSetupEvidence
    def start_core(foe,*)
      p=AlolaPrimaryV01SchoolStoryProbe
      if p.role
        actual=foe.party.map { |mon| [mon.species,mon.form,mon.level,mon.item_id,mon.gender] }
        A.need(actual==[p.wanted_roster],"incorrect USUM roster before scaling: #{actual.inspect}")
        p.source_teams << actual.first
      end
      super
    end
  end

  module SchoolBattleInput
    def create_battle_scene
      scene=super
      if AlolaPrimaryV01SchoolStoryProbe.role
        scene.extend(AlolaPrimaryV01HauProbe::SceneInput)
        scene.extend(SchoolBattleEvidence)
      end
      scene
    end
  end

  module SchoolBattleEvidence
    def pbEndBattle(result)
      p=AlolaPrimaryV01SchoolStoryProbe
      p.last_end=[result,@battle.turnCount,@battle.pbParty(0).compact.map { |m| [m.species,m.hp,m.totalhp] },
        @battle.pbParty(1).compact.map { |m| [m.species,m.hp,m.totalhp,m.ability_id,m.moves.map(&:id)] }]
      super
    end
    def pbStartBattle(battle)
      p=AlolaPrimaryV01SchoolStoryProbe
      team=battle.pbParty(1).compact
      actual=team.map { |mon| [mon.species,mon.form,mon.level,mon.item_id,mon.gender] }
      A.need(actual.one? && [0,1,3,4].all? { |i| actual.first[i]==p.wanted_roster[i] } &&
        actual.first[2].is_a?(Integer), "unexpected scaled School roster #{actual.inspect}")
      p.native_teams << actual.first
      super
    end
  end

  module ItemWitness
    def pbMessage(line,*args,**kwargs,&b)
      q=AlolaPrimaryV01SchoolStoryProbe.chat
      return super unless q
      q << line
      0
    end

    def pbItemBall(item,*args,**kwargs,&b)
      result=super
      q=AlolaPrimaryV01SchoolStoryProbe.items
      q << [item,result] if q
      result
    end
    private :pbMessage,:pbItemBall
  end

  def self.install!
    TrainerBattle.singleton_class.prepend(SchoolSetupEvidence)
    BattleCreationHelperMethods.singleton_class.prepend(SchoolBattleInput)
    Object.prepend(ItemWitness)
    self.source_teams=[]
    self.native_teams=[]
    self.chat=[]
    self.items=[]
  end

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-school-story-#{tag}.csv",chomp:true).each do |line|
      direction,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(direction,[id,x,y])
    end
  end

  def self.try_battle(role, result)
    name,map,id,_,xy,face,_,_,gender=S::TRAINERS.fetch(role)
    p=S.progress($PokemonGlobal.instance_variable_get(S::WINS))
    expected=p&.expected(role)
    will_fight=[:won,:retry].include?(result)
    if will_fight
      A.need(expected,"proof expected a real battle for #{name}")
      spec,form,level,item=role==:emily ? [expected[0],0,expected[1],nil] : expected
      self.wanted_roster=[spec,form,level,item,gender]
      self.role=role
    end
    before=[source_teams.size,native_teams.size]
    at=[map,*xy]
    AlolaPrimaryV01SchoolyardProbe.action(id,face,at,at,face,timeout:(will_fight ? 95 : 25))
    A.need(S.outcome==result,"#{role} returned #{S.outcome.inspect}, expected #{result}; native=#{native_teams.last.inspect}; end=#{last_end.inspect}; party=#{ $player.party.map { |mon| [mon.species,mon.level,mon.hp,mon.totalhp] }.inspect }")
    bump=will_fight ? 1 : 0
    A.need([source_teams.size,native_teams.size]==before.map { |n| n+bump },
      "School battle wasn't run exactly once or should not have started")
  ensure
    self.role=self.wanted_roster=nil
  end

  E=AlolaPrimaryV01SchoolEntryProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  C=BlueAlolaV01OutskirtsCenter
  W=AlolaPrimaryV01OutskirtsCenterProbe
  G=BlueAlolaV01SchoolGifts
  B=6095
  INSIDE_FRONT=[B,29,13].freeze
  YARD_FRONT=[6030,26,14].freeze
  UPSTAIRS=[B,26,23].freeze
  EMILY=[B,13,24].freeze
  HOST=[6030,26,24].freeze

  def self.fixture_move(symbol,weak:false,win_level:14)
    mon=$player.party.first
    A.need(mon && !$player.party.empty? && GameData::Move.exists?(symbol),"invalid scratch battle setup")
    mon.level=weak ? 1 : win_level
    mon.calc_stats
    mon.moves=[Pokemon::Move.new(symbol)]
    mon.heal
    mon.hp=1 if weak
    H.move=symbol
  end

  def self.status
    p=S.progress($PokemonGlobal.instance_variable_get(S::WINS))
    p && p.checkpoint.fetch("wins")
  end

  def self.validate_reward(role,item,before,n)
    A.need(G.candidate(role)==item && G.received?(role) &&
      HalaInventory.inventory==before.merge(item=>before.fetch(item,0)+n),
      "School reward #{role} did not exactly match native bag delta")
  end

  HalaInventory=BlueAlolaPrimaryHalaHandoff::REWARD

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"School student save outside profile")
    prior=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"School student save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    install!
    A.need(C.visited? && S.welcomed? && W.checkpoint==[*C::COUNTER,8] &&
      !File.exist?("Data/Map6001.rxdata"),"School student proof must have no City")
    if phase=="school_story_v01"
      A.need(A.position==E::STAIRS && status==[] && !S.announced?,"wrong initial School story")
      accepted=false
      S.define_singleton_method(:ask) { |_| accepted }
      saved_team=Marshal.dump($player.party)
      H.commands=0
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        E.leg("stairs-side")
        Y.action(1,4,E::SIDE_IN,Y::SIDE,2)
        walk("side-welcome")
        Y.action(4,6,HOST,HOST,6)
        A.need(S.welcomed? && G.received?(:intro),"School gift not attached to Kukui's actual introduction")
        walk("welcome-joseph-early")
        try_battle(:joseph,:locked)
        walk("joseph-hiromi")
        try_battle(:hiromi,:declined)
        accepted=true
        fixture_move(:GROWL,weak:true)
        try_battle(:hiromi,:retry)
        A.need(status==[] && !S.announced?,"loss created School progress")
        # Run an actual two-hit Fighting attack so Sturdy cannot survive a single
        # hit. The temporary party exists only during the Hiromi retry fixture.
        weak_party=$player.party.dup
        begin
          A.need(GameData::Species.exists?(:LUCARIO) && GameData::Move.exists?(:DOUBLEKICK),
            "no native resilient School retry fixture")
          atk=Pokemon.new(:LUCARIO,42)
          atk.iv[:ATTACK]=31
          atk.ev[:ATTACK]=252
          atk.ev[:DEFENSE]=252
          atk.calc_stats
          atk.moves=[Pokemon::Move.new(:DOUBLEKICK)]
          atk.heal
          $player.party.replace([atk])
          H.move=:DOUBLEKICK
          try_battle(:hiromi,:won)
        ensure
          $player.party.replace(weak_party)
        end
        try_battle(:hiromi,:already_won)
        walk("hiromi-joey")
        fixture_move(:EARTHPOWER)
        try_battle(:joey,:won)
        A.need(status==%w[hiromi joey],"School outdoor completion did not persist")
        walk("joey-side")
        Y.action(2,8,Y::SIDE,E::SIDE_IN,6)
        walk("side-mia")
        fixture_move(:FLAMETHROWER)
        before=HalaInventory.inventory
        try_battle(:mia,:won)
        validate_reward(:mia,:ORANBERRY,before,3)
        walk("mia-stair")
        Y.action(3,6,E::STAIRS,E::STAIRS,6)
        A.need(!S.announced?,"three youngsters unlocked the second floor")
        walk("stair-side")
        Y.action(1,4,E::SIDE_IN,Y::SIDE,2)
        walk("side-joseph")
        fixture_move(:PSYCHIC)
        before=HalaInventory.inventory
        workup=G.candidate(:joseph)
        A.need(workup && GameData::Item.get(workup).move==:WORKUP,"no native Work Up machine")
        try_battle(:joseph,:won)
        validate_reward(:joseph,workup,before,1)
        try_battle(:joseph,:already_won)
        A.need(S.announced? && status==%w[hiromi joey mia joseph],"no authentic announcement after fourth student")
        walk("joseph-front")
        Y.action(3,8,YARD_FRONT,INSIDE_FRONT,8)
        walk("front-stair")
        Y.action(3,6,E::STAIRS,UPSTAIRS,4)
        walk("upstairs-emily")
        original=AlolaStarterEvent.receipt.fetch("species")
        fixture_move({"ROWLET"=>:SURF,"LITTEN"=>:THUNDERBOLT,"POPPLIO"=>:FLAMETHROWER}.fetch(original))
        before=HalaInventory.inventory
        try_battle(:emily,:won)
        validate_reward(:emily,:GREATBALL,before,5)
        try_battle(:emily,:already_won)
        A.need(status==%w[hiromi joey mia joseph emily] && native_teams.size==6 && source_teams.size==6,
          "School progress bypassed a native battle or recorded a duplicate")
        $player.party.replace(Marshal.load(saved_team))
      end
      A.need(File.binread(slot)==prior && Dir.empty?(box) && Game.save("File A",safe:true),
        "School chapter proof wrote outside scratch save")
      marker=MARK
    else
      A.need(phase=="school_story_v01_cold" && A.position==EMILY && S.announced? &&
        status==%w[hiromi joey mia joseph emily] && [:intro,:mia,:joseph,:emily].all? { |x| G.received?(x) },
        "School wins, prizes or upper room vanished upon reopening")
      H.scene(box) do
        walk("emily-stair")
        Y.action(4,6,UPSTAIRS,E::STAIRS,4)
        walk("stair-front")
        Y.action(2,2,INSIDE_FRONT,YARD_FRONT,2)
      end
      A.need(File.binread(slot)==prior && Dir.empty?(box) && W.checkpoint==[*C::COUNTER,8],
        "School story reopen changed the checkpoint or source bytes")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
