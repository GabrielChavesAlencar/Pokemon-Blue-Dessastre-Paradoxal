# frozen_string_literal: true
require_relative "alola_primary_v01_exeggutor_flute"
module BlueAlolaV01PoniSkullGate
  F=BlueAlolaV01ExeggutorFlute
  X=F::X
  L=F::L
  A=F::A
  INV=F::INV
  FIELD=:@blue_alola_v01_poni_skull_canyon
  ENTER=:blue_alola_v01_poni_skull_canyon_enter
  HOOK=:blue_alola_v01_poni_skull_canyon_end
  CRYSTAL=:POISONIUMZ
  ORDER=[:first,:last,:plumeria,:heal].freeze
  TYPES={first: :ALOLAN_USUM_SKULL_GRUNT_WOMAN,last: :ALOLAN_USUM_SKULL_GRUNT_MAN}.freeze
  ACTORS={
    first:[6,[28,10],[28,11],"Primeira recruta no caminho do cânion","NPC_USUM_Skull_Grunt_Woman","fight(:first)"],
    last:[7,[28,6],[28,7],"Segundo recruta no caminho do cânion","NPC_USUM_Skull_Grunt_Man","fight(:last)"],
    plumeria:[8,[29,5],[29,6],"Plumeria pede para resgatar Guzma","AlolaV01SkullGrunt","plumeria"],
    lillie:[9,[27,5],[27,6],"Lillie no portão de Vast Poni Canyon","AlolaV01LillieKanto","lillie"],
  }.freeze
  TEAM={
    first:[[:EKANS,0,45,1,[:GASTROACID,:BELCH,:HAZE,:COIL]]],
    last:[
      [:FOMANTIS,0,45,0,[:SYNTHESIS,:SLASH,:SWEETSCENT,:SOLARBEAM]],
      [:MAREANIE,0,45,0,[:RECOVER,:POISONJAB,:VENOMDRENCH,:PINMISSILE]],
      [:HOUNDOUR,0,45,0,[:FEINTATTACK,:EMBARGO,:FOULPLAY,:FLAMETHROWER]],
      [:GOLBAT,0,45,0,[:MEANLOOK,:LEECHLIFE,:HAZE,:VENOSHOCK]],
      [:RATICATE,1,45,0,[:SUCKERPUNCH,:SUPERFANG,:DOUBLEEDGE,:ENDEAVOR]],
    ],
  }.freeze

  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(text); pbMessage(text.dup); end
    def state
      return nil unless F.owned?
      r=$PokemonGlobal.instance_variable_get(FIELD) || []
      return nil unless r.is_a?(Array) && r==r.uniq && (r-ORDER-[:reward]).empty?
      k=r.select { |x| ORDER.include?(x) }
      r if k==ORDER.take(k.size) && (!r.include?(:reward) || r.include?(:plumeria))
    end
    def canyon_ready?; state && state.include?(:heal); end
    def record(r,key)
      $PokemonGlobal.instance_variable_set(FIELD,r+[key])
      reveal
    end
    def owns?(key)
      i,at,st,label,art,call=ACTORS.fetch(key)
      e=X.actor(6075,[52,43],i,at,st,8,"Alola V01: "+label)
      e && e.character_name==art &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoniSkullGate.#{call}"],[]])
    end
    def reveal
      m=$game_map
      r=state
      return unless r && m && m.map_id==6075 && [m.width,m.height]==[52,43]
      visible={first:!r.include?(:first),last:r.include?(:first) && !r.include?(:last),
               plumeria:r.include?(:last) && !r.include?(:reward),lillie:r.include?(:plumeria)}
      visible.each { |k,on| $game_self_switches[[6075,ACTORS[k][0],"B"]]=on }
      m.need_refresh=true
    end
    def create(row)
      sp,form,lv,g,moves=row
      return nil unless GameData::Species.exists?(sp) && GameData::Species.get_species_form(sp,form).form==form &&
        moves.all? { |m| GameData::Move.exists?(m) }
      p=Pokemon.new(sp,lv)
      p.form=form if form!=0
      p.gender=g
      p.moves=moves.map { |id| Pokemon::Move.new(id) }
      p
    end
    def fight(key)
      armed=false
      @outcome=:blocked
      r=state
      return unless r && TEAM.key?(key) && owns?(key) && !r.include?(key) && (key==:first || r.include?(:first))
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      type=TYPES.fetch(key)
      party=TEAM.fetch(key).map { |row| create(row) }
      return @outcome=:missing_catalog unless party.none?(&:nil?) && pbResolveBitmap("Graphics/Trainers/#{type}")
      unless GameData::TrainerType.exists?(type)
        GameData::TrainerType.register(id:type,real_name:"Equipe Skull",gender:(key==:first ? 1 : 0),base_money:32,skill_level:75)
      end
      foe=NPCTrainer.new("Recruta Skull",type,0)
      foe.party=party
      foe.lose_text="Onde o Guzma se meteu?"
      @battle_key=key
      armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(foe)
      A.need(stamp==[d,true] && state==r && owns?(key),"Ancient Poni Skull event lost its source battle")
      return @outcome=:retry if d==2
      A.need(d==1,"Skull gate requires actual wins")
      record(r,key)
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
    def plumeria
      @outcome=:blocked
      r=state
      return unless r && r.include?(:last) && owns?(:plumeria)
      unless r.include?(:plumeria)
        say("Plumeria: Parem. Não quero outra luta. Desculpe pelo que fizemos com Lillie.")
        say("Plumeria: Se você tem chance de trazer Guzma de volta, resgate-o, por favor.")
        record(r,:plumeria)
      end
      return @outcome=:already_given if state.include?(:reward)
      return @outcome=:missing_catalog unless GameData::Item.exists?(CRYSTAL) && GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      old=INV.inventory
      unless $bag.has?(CRYSTAL) || ($bag.can_add?(CRYSTAL,1) && pbReceiveItem(CRYSTAL,1))
        A.need(INV.inventory==old,"Ancient Poni lost the Poisonium Z in a full bag")
        say("Plumeria: Guardo o Poisonium Z até você ter espaço. Pode seguir com Lillie.")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==old.merge(CRYSTAL=>[1,old.fetch(CRYSTAL,0)].max),"Poisonium Z duplicated")
      record(state,:reward)
      @outcome=:rewarded
    end
    def lillie
      @outcome=:blocked
      r=state
      return unless r && r.include?(:plumeria) && owns?(:lillie)
      return @outcome=:already_healed if r.include?(:heal)
      $player.party.each(&:heal)
      say("Lillie: Seus Pokémon precisam estar prontos. Vamos ao cânion juntos.")
      record(r,:heal)
      @outcome=:healed
    end
    def install!
      return false unless F.prepare_catalog!
      EventHandlers.add(:on_enter_map,ENTER,proc { reveal })
      reveal
      true
    end
  end
end
