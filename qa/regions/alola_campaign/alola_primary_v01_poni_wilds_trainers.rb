# frozen_string_literal: true
require_relative "alola_primary_v01_poni_wild_encounters"
module BlueAlolaV01PoniWildsTrainers
  P=BlueAlolaV01PoniWilds
  X=P::X
  L=P::L
  A=P::A
  INV=P::P::INV
  FIELD=:@blue_alola_v01_poni_wilds_trainers
  HOOK=:blue_alola_v01_poni_wilds_trainers_end
  NORMAL=[:elwood,:couple,:lindsey,:kekoa,:fil].freeze
  JULIA=:julia
  REWARD=:FOCUSSASH
  ACTORS={
    elwood:[3,[21,30],[21,31],"Elwood de Poni Wilds","NPC_USUM_AceTrainer_Man","fight(:elwood)"],
    couple:[4,[34,25],[34,26],"Cara e Douglas em Poni Wilds","AlolaV01MomKanto","fight(:couple)"],
    douglas:[5,[35,25],[35,26],"Douglas em Poni Wilds","NPC_USUM_Black_Belt","couple_hint"],
    lindsey:[6,[13,15],[13,16],"Lindsey de Poni Wilds","NPC_USUM_AceTrainer_Woman","fight(:lindsey)"],
    kekoa:[7,[30,8],[30,9],"Kekoa de Poni Wilds","NPC_USUM_AceTrainer_Man","fight(:kekoa)"],
    fil:[8,[43,28],[43,29],"Cozinheiro Fil em Poni Wilds","NPC_USUM_Cook","fight(:fil)"],
    julia:[9,[46,19],[46,20],"Julia no desafio de Poni Wilds","AlolaV01LillieKanto","fight(:julia)"],
  }.freeze
  ACE=:ALOLAN_USUM_ACETRAINER_MAN
  ACE_F=:ALOLAN_USUM_ACETRAINER_WOMAN
  TYPES={
    elwood:[["Elwood",ACE,0,68]],couple:[["Cara",:COOLTRAINER_F,1,36],["Douglas",:ALOLAN_USUM_BLACK_BELT,0,36]],
    lindsey:[["Lindsey",ACE_F,1,68]],kekoa:[["Kekoa",ACE,0,68]],fil:[["Fil",:ALOLAN_USUM_COOK,0,40]],
    julia:[["Julia",:COOLTRAINER_F,1,40]],
  }.freeze
  TEAMS={
    elwood:[[[:TROPIUS,0,45,0,nil],[:LILLIGANT,0,46,1,nil]]],
    couple:[[[:MIENFOO,0,44,1,nil]],[[:MIENFOO,0,45,0,nil]]],
    lindsey:[[[:GARBODOR,0,45,1,nil],[:TOXAPEX,0,46,1,:POISONIUMZ]]],
    kekoa:[[[:GRANBULL,0,45,1,nil],[:SHARPEDO,0,45,0,nil],[:AMPHAROS,0,46,0,nil]]],
    fil:[[[:EXEGGCUTE,0,44,0,:LEFTOVERS],[:RIBOMBEE,0,44,0,:LEFTOVERS]]],
    julia:[4.times.map { |i| [:ORICORIO,i,46,1,:FOCUSSASH].freeze }.freeze],
  }.freeze
  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Aceitar esta batalha de Poni Wilds?"); end
    def state
      return nil unless P.ready?
      r=$PokemonGlobal.instance_variable_get(FIELD) || []
      return nil unless r.is_a?(Array) && r==r.uniq && (r-NORMAL-[:julia,:gift]).empty?
      return nil if r.include?(:julia) && !(NORMAL-r).empty? || r.include?(:gift) && !r.include?(:julia)
      r
    end
    def add(r,k); $PokemonGlobal.instance_variable_set(FIELD,r+[k]); end
    def owns?(tag)
      i,xy,st,label,sprite,cmd=ACTORS.fetch(tag)
      e=X.actor(6074,[52,43],i,xy,st,8,"Alola V01: "+label)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoniWildsTrainers.#{cmd}"],[]])
    end
    def douglas?
      id,xy,_,label,art,cmd=ACTORS.fetch(:douglas)
      actor=$game_map.events[id]
      actor && actor.name=="Alola V01: "+label && [actor.x,actor.y]==xy && actor.character_name==art &&
        L.exact_commands?(actor.list,[355,0],[["BlueAlolaV01PoniWildsTrainers.#{cmd}"],[]])
    end
    def couple_hint
      say("Douglas: Vamos lutar juntos. Fale com Cara quando tiver dois Pokémon aptos.") if state && owns?(:douglas)
    end
    def build(spec)
      species,form,level,sex,item=spec
      p=GameData::Species.get_species_form(species,form) if GameData::Species.exists?(species)
      return nil unless p && p.species==species && p.form==form && (!item || GameData::Item.exists?(item))
      o=Pokemon.new(species,level)
      o.form=form if form!=0
      o.gender=sex
      o.item=item
      o.reset_moves
      o
    end
    def trainer(info,team)
      name,type,g,bill=info
      return nil unless pbResolveBitmap("Graphics/Trainers/#{type}")
      unless GameData::TrainerType.exists?(type)
        GameData::TrainerType.register(id:type,real_name:name,gender:g,base_money:bill,skill_level:75)
      end
      t=NPCTrainer.new(name,type,0)
      t.party=team.map { |row| build(row) }
      return nil if t.party.any?(&:nil?)
      t.lose_text="Foi uma excelente luta."
      t
    end
    def focus_sash(r)
      return :already_awarded if r.include?(:gift)
      return :missing_catalog unless GameData::Item.exists?(REWARD)
      old=INV.inventory
      unless $bag.can_add?(REWARD,1) && pbReceiveItem(REWARD,1)
        A.need(INV.inventory==old,"Julia's Focus Sash was lost to a full bag")
        return :bag_full
      end
      A.need(INV.inventory==old.merge(REWARD=>old.fetch(REWARD,0)+1),"Julia duplicated her Focus Sash")
      add(r,:gift)
      :awarded
    end
    def fight(k)
      armed=false
      @outcome=:blocked
      r=state
      return unless r && TYPES.key?(k) && owns?(k)
      if r.include?(k)
        return @outcome=(k==JULIA ? focus_sash(r) : :already_won)
      end
      if k==JULIA && !(NORMAL-r).empty?
        say("Julia: Enfrente todos os outros treinadores de Poni Wilds. Então poderei aceitar o desafio.")
        return @outcome=:other_trainers
      end
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      duo=k==:couple
      return @outcome=:need_two if duo && (!douglas? || $player.able_party.size<2)
      foes=TYPES.fetch(k).zip(TEAMS.fetch(k)).map { |inf,team| trainer(inf,team) }
      return @outcome=:missing_catalog if foes.any?(&:nil?)
      if k==:lindsey
        return @outcome=:missing_catalog unless GameData::Item.exists?(:ZRING) && GameData::Item.get(:ZRING).has_flag?("ZRing")
        foes.first.items=[:ZRING]
      end
      return @outcome=:declined unless ask
      @battle_key=k
      armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule(duo ? "2v2" : "single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(*foes)
      A.need(stamp==[d,true] && state==r && owns?(k),"Poni trainer battle lost the real event")
      return @outcome=:retry if d==2
      A.need(d==1,"Poni trainer victory not confirmed by engine")
      add(r,k)
      if k==JULIA
        focus_sash(state)
      end
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
  end
end
