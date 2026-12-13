# frozen_string_literal: true
require_relative "alola_primary_v01_aether_lab_search"
module BlueAlolaV01AetherCounterattack
  S=BlueAlolaV01AetherLabSearch
  B=S::B
  F=B::F
  A=S::A
  X=S::X
  L=S::L
  W=S::W
  G=BlueAlolaV01AetherHouseGladion
  ENTER=:blue_alola_v01_aether_counterattack_enter
  FIELD=:@blue_alola_v01_aether_counterattack
  HOOK=:blue_alola_v01_aether_counterattack_end
  ORDER=[:hau,:wicke,:gladion,:faba].freeze
  MAN=S::MAN
  WOMAN=S::WOMAN
  ACTORS={
    hau:[7,[19,8],[19,9],"Recepção: primeira dupla Aether",MAN,"battle(:hau)"],
    hau_other:[8,[20,8],[20,9],"Recepção: segunda guarda Aether",WOMAN,"warning"],
    gladion:[9,[16,6],[16,7],"Recepção: dupla enfrentada com Gladion",MAN,"battle(:gladion)"],
    gladion_other:[10,[17,6],[17,7],"Recepção: reforço oeste",MAN,"warning"],
    faba:[11,[23,5],[23,6],"Recepção: Faba e reforços",MAN,"battle(:faba)"],
    faba_other:[12,[22,5],[22,6],"Recepção: reforço de Faba",WOMAN,"warning"],
  }.freeze
  OTHER={hau: :hau_other,gladion: :gladion_other,faba: :faba_other}.freeze
  ENEMIES={
    hau: [[[:ANORITH,0,41,0]],[[:LILEEP,0,41,0]]],
    gladion: [[[:MAGMAR,0,42,0],[:HOUNDOOM,0,42,0]],[[:ELECTABUZZ,0,42,0],[:MANECTRIC,0,42,0]]],
    faba: [[],[[:LEDIAN,0,42,0],[:PUPITAR,0,42,0]]],
  }.freeze
  FABA=[
    [:CLAYDOL,0,44,2,:LEVITATE,[:EARTHPOWER,:EXTRASENSORY,:ANCIENTPOWER,:GRASSKNOT],nil],
    [:BRUXISH,0,44,0,:STRONGJAW,[:AQUAJET,:CRUNCH,:PSYCHICFANGS,:WATERFALL],nil],
    [:HYPNO,0,45,0,:INSOMNIA,[:PSYCHIC,:HYPNOSIS,:FOCUSBLAST,:NIGHTMARE],nil],
  ].freeze
  GLADION=[
    [:TYPENULL,0,44,2,:BATTLEARMOR,[:PURSUIT,:CRUSHCLAW,:XSCISSOR,:IRONHEAD],nil],
    [:GOLBAT,0,43,0,:INNERFOCUS,[:ACROBATICS,:POISONFANG,:VENOSHOCK,:STEELWING],nil],
    [:ZOROARK,0,43,0,:ILLUSION,[:SNARL,:HYPERVOICE,:GRASSKNOT],nil],
  ].freeze
  HAU_RESERVES=[
    [:NOIVERN,0,42,0,:INFILTRATOR,[:DRAGONPULSE,:AIRCUTTER],nil],
    [:TAUROS,0,42,0,:INTIMIDATE,[:HORNATTACK,:PURSUIT],nil],
  ].freeze
  HAU_VARIANTS={
    "ROWLET"=>[[:FLAREON,0,42,0,:FLASHFIRE,[:FIREFANG,:QUICKATTACK],nil],
                [:PRIMARINA,0,44,0,:TORRENT,[:WATERPULSE,:DISARMINGVOICE],:WATERIUMZ]],
    "LITTEN"=>[[:VAPOREON,0,42,0,:WATERABSORB,[:WATERPULSE,:QUICKATTACK],nil],
                [:DECIDUEYE,0,44,0,:OVERGROW,[:RAZORLEAF,:SPIRITSHACKLE],:GRASSIUMZ]],
    "POPPLIO"=>[[:LEAFEON,0,42,0,:LEAFGUARD,[:GIGADRAIN,:QUICKATTACK],nil],
                 [:INCINEROAR,0,44,0,:BLAZE,[:FIREFANG,:DARKESTLARIAT],:FIRIUMZ]],
  }.freeze

  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(line); pbMessage(line.dup); end
    def state
      return nil unless S.documents_found?
      r=$PokemonGlobal.instance_variable_get(FIELD) || []
      r if r.is_a?(Array) && r.size<=ORDER.size && r==ORDER.take(r.size)
    end
    def secured?; state==ORDER; end
    def reveal
      r=state
      return unless r && F.hall?
      $game_self_switches[[6089,4,"C"]]=true
      OTHER.each do |key,other|
        visible=!r.include?(key) && ORDER[r.size]==key
        [key,other].each { |k| $game_self_switches[[6089,ACTORS[k][0],"B"]]=visible }
      end
      $game_map.need_refresh=true
    end
    def record(r,key)
      $PokemonGlobal.instance_variable_set(FIELD,r+[key])
      reveal
    end
    def owns?(key)
      i,xy,stand,label,sprite,action=ACTORS.fetch(key)
      e=X.actor(6089,[38,54],i,xy,stand,8,"Alola V01: "+label)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherCounterattack.#{action}"],[]])
    end
    def secondary_present?(key)
      i,xy,_,label,sprite,action=ACTORS[OTHER.fetch(key)]
      e=$game_map.events.fetch(i,nil)
      e && [e.x,e.y]==xy && e.name=="Alola V01: "+label && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherCounterattack.#{action}"],[]])
    end
    def warning
      say("Funcionário Aether: Vocês não têm autorização para ir ao jardim.")
    end
    def wicke
      @outcome=:blocked
      r=state
      return unless r
      e=X.actor(6089,[38,54],4,[19,13],[19,14],8,"Alola V01: Wicke no primeiro encontro")
      return unless e && e.character_name==WOMAN &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherCounterattack.wicke"],[]])
      return @outcome=:already_healed if r.include?(:wicke)
      return unless r==[:hau]
      $player.party.each(&:heal)
      say("Wicke: Gladion, deixe que eu cuide dos Pokémon. A saída norte leva aos jardins.")
      record(r,:wicke)
      @outcome=:healed
    end
    def build(spec)
      spec=spec.dup
      spec[5]=spec[5].map { |m| m==:PURSUIT && !GameData::Move.exists?(m) ? :PAYBACK : m }
      W.build(spec)
    end
    def partner(key)
      case key
      when :gladion
        [G::TYPE,"Gladion",GLADION.map { |row| build(row) }]
      when :hau
        [S::HAU,"Hau",[S.hau_raichu]]
      when :faba
        state=BlueAlolaV01Route5Story.state
        starter=state && state["starter"]
        branch=HAU_VARIANTS[starter]; lead=S::RAICHU[starter]
        return nil unless branch && lead
        lead=lead.dup; lead[2]=43
        [S::HAU,"Hau",[lead,HAU_RESERVES.first,branch.first,HAU_RESERVES.last,branch.last].map { |row| build(row) }]
      end
    end
    def enemies(key)
      ENEMIES.fetch(key).each_with_index.map do |specs,i|
        if key==:faba && i==0
          return nil unless pbResolveBitmap("Graphics/Trainers/#{F::TYPE}")
          unless GameData::TrainerType.exists?(F::TYPE)
            GameData::TrainerType.register(id:F::TYPE,real_name:"Chefe da Fundação Aether",gender:0,base_money:120,skill_level:85)
          end
          p=FABA.map { |row| build(row) }
          return nil if p.any?(&:nil?)
          t=NPCTrainer.new("Faba",F::TYPE,0)
          t.party=p
          t.lose_text="Abro a passagem. Mas vocês não sabem o que está em jogo."
          next t
        end
        employee_type=S::D::TYPE.fetch(i==0 || key==:gladion ? :man : :woman)
        built=specs.map { |row| S.make_enemy(*row,employee_type) }
        return nil if built.any?(&:nil?)
        trainer=built.first
        trainer.party=built.flat_map(&:party)
        trainer
      end
    end
    def battle(key)
      prior_partner=nil
      armed=false
      @outcome=:blocked
      r=state
      return unless r && ENEMIES.key?(key) && ORDER[r.size]==key && owns?(key) && secondary_present?(key)
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      foes=enemies(key)
      spec=partner(key)
      return @outcome=:missing_catalog unless foes && spec && !spec[2].any?(&:nil?) &&
        pbResolveBitmap("Graphics/Trainers/#{spec[0]}")
      unless GameData::TrainerType.exists?(spec[0])
        GameData::TrainerType.register(id:spec[0],real_name:spec[1],gender:0,base_money:120,skill_level:80)
      end
      side=NPCTrainer.new(spec[1],spec[0],0)
      side.party=spec[2]
      side.party.each { |p| p.owner=Pokemon::Owner.new_from_trainer(side); p.calc_stats }
      say("#{side.name}: Eu luto com você.")
      prior_partner=$PokemonGlobal.partner
      $PokemonGlobal.partner=[spec[0],spec[1],side.id,side.party]
      @battle_key=key
      armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("2v2","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(*foes)
      A.need(stamp==[d,true] && state==r && owns?(key),"Aether 1F lost its real multi battle")
      return @outcome=:retry if d==2
      A.need(d==1,"Aether 1F did not earn native victory")
      say("Faba: Já que insistem, vou liberar a porta norte.") if key==:faba
      record(r,key)
      @outcome=:won
    ensure
      if armed
        $PokemonGlobal.partner=prior_partner
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
    def install!
      EventHandlers.add(:on_enter_map,ENTER,proc { reveal })
      reveal
      true
    end
  end
end
