# Minimal fixture helper for the Windows game DLL (Ruby stdlib is not vendored).
class OpenStruct
  def initialize(**fields);@fields=fields;end
  def method_missing(key,*args)
    if key.to_s.end_with?("=") && args.size==1
      @fields[key.to_s.delete_suffix("=").to_sym]=args[0]
    elsif args.empty? && @fields.key?(key)
      @fields.fetch(key)
    else
      super
    end
  end
end

module PaldeaKitakamiFinalSign
  module A
    STORE=:@story
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module D
    module F
      def self.owner?(map,event,id,label); event.id==id && event.name==label; end
    end
    module G
      def self.base_ending?(global); global.finished_base; end
    end
  end
  module F
    def self.place?(key,map,event,id,hero)
      key==:family && map.map_id==8063 && hero.x==4 && event.name=="Grandpa" && event.id==id
    end
  end
  def self.phase(global); global.fieldwork; end
  def self.ready?(global,bag); global.handed_mask && bag; end
end
BLUE_PALDEA_KITAKAMI_CRYSTAL={carmine:[8080,[15,6],"Fight"],collect:[8080,[14,7],"Crystal"]}.freeze
module PaldeaKitakamiCrystal
  T=PaldeaKitakamiFinalSign
  F=T::F
  D=T::D
  A=T::A
  KEY="paldea.story.teal_mask.crystal_pool.v1".freeze
  CLUSTER=:PALDEA_CRYSTAL_CLUSTER
  OWNER="PaldeaKitakamiCrystalPool".freeze
  STEPS=[:summit,:milotic,:cluster,:theft].freeze
  FOE={
    before:[30,[:TWISTER,:WATERPULSE,:DISARMINGVOICE,:RAINDANCE].freeze].freeze,
    after:[73,[:DRAGONPULSE,:SURF,:ICEBEAM,:RAINDANCE].freeze].freeze,
  }.freeze

  def self.phase(global)
    step=A.current_state(global)[KEY]
    raise ArgumentError,"Invalid Crystal Pool state" unless step.nil? || STEPS.include?(step)
    step
  end

  def self.ready?(global,bag)
    T.phase(global)==:rest && T.ready?(global,bag)
  end

  def self.place?(kind,map,event,id,hero)
    return F.place?(:family,map,event,id,hero) if kind==:family
    row=BLUE_PALDEA_KITAKAMI_CRYSTAL[kind]
    return false unless row && map && hero
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && D::F.owner?(map,event,id,label)
  end

  def self.commit_for(key,global,before,value)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(key=>value).freeze)
    true
  end

  def self.commit(global,before,value)
    commit_for(KEY,global,before,value)
  end

  def self.register
    stock=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return false unless stock && stock.is_key_item?
    item=GameData::Item.try_get(CLUSTER)
    unless item
      GameData::Item.register(id:CLUSTER,real_name:"Aglomerado de Cristal",real_name_plural:"Aglomerados de Cristal",
        real_description:"Cristais da lagoa de Kitakami, usados para reparar a máscara.",
        price:0,pocket:stock.pocket,consumable:false,show_quantity:false,flags:["KeyItem",OWNER])
      item=GameData::Item.try_get(CLUSTER)
    end
    item && item.is_key_item? && item.flags.include?(OWNER) && item.pocket==stock.pocket
  end

  def self.interact(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,register:)
    return :wrong_owner unless place?(kind,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag)
    before=A.current_state(global)
    old=phase(global)
    next_step={[:family,nil]=>:summit,[:collect,:milotic]=>:cluster,[:family,:cluster]=>:theft}[[kind,old]]
    return :locked unless next_step
    return :missing_cluster if next_step==:theft && !bag.has?(CLUSTER)
    return :declined unless present.call(next_step)==true
    return :wrong_owner unless place?(kind,map,event,id,hero) && still_here.call && A.current_state(global)==before
    if next_step==:cluster
      return :no_space unless register.call && (bag.has?(CLUSTER) || bag.add(CLUSTER))
    end
    if next_step==:theft
      return :missing_cluster unless bag.remove(CLUSTER)
      begin
        return :theft if commit(global,before,:theft)
      rescue StandardError
        bag.add(CLUSTER)
        raise
      end
      bag.add(CLUSTER)
      return :wrong_owner
    end
    commit(global,before,next_step) ? next_step : :wrong_owner
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless place?(:carmine,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:summit
    return :need_party unless player && player.party.any?(&:able?)
    return :busy if @active
    @active=true
    begin
      before=A.current_state(global)
      profile=D::G.base_ending?(global) ? :after : :before
      result=battle.call(profile,FOE.fetch(profile))
      return :unfinished unless [1,2].include?(result) && still_here.call && A.current_state(global)==before
      if result==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      commit(global,before,:milotic) ? :milotic : :unfinished
    ensure
      @active=false
    end
  end

  module ProtectCrystalMilotic
    def pbRegisterItem(idx,item,*args)
      sealed=PaldeaKitakamiCrystal.locked_milotic
      if sealed && @party2&.any? { |mon| mon.equal?(sealed) } && GameData::Item.try_get(item)&.is_poke_ball?
        pbDisplay("Este Pokémon não pode ser capturado.")
        return false
      end
      super
    end
  end

  def self.locked_milotic; @locked_milotic; end

  def self.make_mon(species,level,ability,moves,item=nil,gender=nil,form:nil)
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                      moves.all? { |m| GameData::Move.exists?(m) } && (!item || GameData::Item.exists?(item))
    pkmn=Pokemon.new(species,level)
    unless form.nil?
      data=GameData::Species.get_species_form(species,form)
      return nil unless data && data.form==form
      pkmn.form=form
      if pkmn.respond_to?(:tera_type=) && species==:OGERPON
        pkmn.tera_type=[:GRASS,:WATER,:FIRE,:ROCK].fetch(form)
      end
      return nil unless pkmn.form==form
    end
    pkmn.ability=ability
    pkmn.item=item if item
    pkmn.gender=gender unless gender.nil?
    pkmn.moves=moves.map { |move| Pokemon::Move.new(move) }
    pkmn.shiny=false
    return nil unless pkmn.ability_id==ability && pkmn.item_id==item && pkmn.moves.map(&:id)==moves
    pkmn
  end

  def self.battle(profile,foe)
    wild_partnership(profile,:MILOTIC,foe[0],:MARVELSCALE,foe[1],gender:1,iv:20,
      partner_battle:true,intro:"Carmine: Um Milotic! Agora é nós dois contra ele.")
  end

  def self.wild_partnership(profile,species,level,ability,moves,gender:,iv:,partner_battle:,intro:,form:nil,item:nil,force_wild_tera:false)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty? ||
                  $PokemonGlobal.partner || !Battle.method_defined?(:pbRegisterItem)
    adapter=PaldeaMossuiRuntime
    ally=nil
    if partner_battle
      type=GameData::TrainerType.try_get(adapter::TYPE)
      return nil if type && !type.flags.include?(adapter::IDENTITY)
      unless type
        return nil unless pbResolveBitmap("Graphics/Trainers/#{adapter::TYPE}") &&
                          pbResolveBitmap("Graphics/Characters/trainer_#{adapter::TYPE}")
        GameData::TrainerType.register(id:adapter::TYPE,real_name:"Treinadora Pokémon",gender:1,
                                       base_money:56,skill_level:50,flags:[adapter::IDENTITY])
      end
      mate=NPCTrainer.new("Carmine",adapter::TYPE)
      party=F::TEAM.fetch(profile).each_with_index.map do |(name,lv,abil,mv,held),i|
        size=profile==:before ? 20 : (i==0 ? 63 : lv)
        make_mon(name,size,abil,mv,held,i==3 ? nil : 1)
      end
      return nil if party.any?(&:nil?)
      ally=[adapter::TYPE,"Carmine",mate.id,party]
    end
    mon=make_mon(species,level,ability,moves,item,gender,form:form)
    return nil unless mon
    mon.iv.each_key { |stat| mon.iv[stat]=iv } unless iv.nil?
    mon.calc_stats
    Battle.prepend(ProtectCrystalMilotic) unless Battle.ancestors.include?(ProtectCrystalMilotic)
    pbMessage(intro)
    begin
      $PokemonGlobal.partner=ally if ally
      @locked_milotic=mon
      [partner_battle ? "2v1" : "single","canLose","cannotRun"].each { |rule| setBattleRule(rule) }
      setBattleRule("wildTerastallize") if force_wild_tera
      setBattleRule("outcomeVar",0)
      WildBattle.start_core(mon)
    ensure
      @locked_milotic=nil
      $PokemonGlobal.partner=nil if ally && $PokemonGlobal.partner.equal?(ally)
      $game_temp.clear_battle_rules
    end
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.pass?(id,event,kind)
    ctx=live(id,event)
    return false unless ctx[:still_here].call && place?(kind,ctx[:map],event,id,ctx[:hero])
    kind==:return || (kind==:go && ready?(ctx[:global],ctx[:bag]) && !!phase(ctx[:global]))
  end

  def self.on_carmine(id,event)
    result=challenge(**live(id,event),player:$player,battle:method(:battle))
    pbMessage("Milotic voltou à água e deixou cristais na margem. Briar diz que eles reagem à energia Terastal.") if result==:milotic
    result
  end

  def self.on_scene(id,event,kind)
    interact(kind,**live(id,event),register:method(:register),present:-> (step) {
      case step
      when :summit then pbMessage("Avô: Para consertar a máscara, preciso de um aglomerado. Procure a Lagoa de Cristal no alto da montanha.")
      when :cluster then pbMessage("Você recolheu o Aglomerado de Cristal.")
      when :theft then pbMessage("Avô: Obrigado pelo cristal. O Kieran levou a máscara para a Praça da Lealdade.")
      end
      true
    })
  end
end

PaldeaKitakamiCrystal.register if defined?(GameData::Item)

Q=PaldeaKitakamiCrystal
$count=0
def check(v,msg); abort msg unless v; $count+=1; end
class Bag
  def initialize; @ids=[]; end
  def has?(id); @ids.include?(id); end
  def add(id); @ids<<id; true; end
  def remove(id); !!@ids.delete(id); end
end
bag=Bag.new
g=OpenStruct.new(fieldwork: :photo,handed_mask:true,finished_base:false)
def current(global,bag,mid,label,x,y)
  { global:global,bag:bag,map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:9,name:label),id:9,
    hero:OpenStruct.new(x:x,y:y),still_here:-> {true} }
end
family=current(g,bag,8063,"Grandpa",4,8)
fight=current(g,bag,8080,"Fight",15,6)
collect=current(g,bag,8080,"Crystal",14,7)
yes=-> (_) {true}
reg=-> {true}
check(Q.interact(:family,**family,present:yes,register:reg)==:locked,"Skipped rest")
g.fieldwork=:rest
check(Q.interact(:family,**family,present:yes,register:reg)==:summit,"Summit not opened")
check(Q.interact(:collect,**collect,present:yes,register:reg)==:locked,"Early reward")
p=OpenStruct.new(party:[OpenStruct.new(able?:true)])
check(Q.challenge(**fight,player:p,battle:-> (_profile,_foe) {4})==:unfinished,"Capture accepted")
check(Q.challenge(**fight,player:p,battle:-> (profile,foe) {
  check(profile==:before && foe==[30,[:TWISTER,:WATERPULSE,:DISARMINGVOICE,:RAINDANCE]],"Early Milotic data")
  2
})==:lost && Q.phase(g)==:summit,"Defeat advanced")
g.finished_base=true
check(Q.challenge(**fight,player:p,battle:-> (profile,foe) {
  check(profile==:after && foe==[73,[:DRAGONPULSE,:SURF,:ICEBEAM,:RAINDANCE]],"Late Milotic data")
  1
})==:milotic,"Victory not recorded")
check(Q.interact(:collect,**collect,present:yes,register:-> {false})==:no_space,"Award failure advanced")
check(Q.interact(:collect,**collect,present:yes,register:reg)==:cluster && bag.has?(Q::CLUSTER),"Physical crystal award")
check(Q.interact(:collect,**collect,present:yes,register:reg)==:locked,"Duplicate crystal")
check(Q.interact(:family,**family,present:yes,register:reg)==:theft && !bag.has?(Q::CLUSTER),"Physical crystal hand-in")
module GameData
  module Item
    def self.try_get(id); OpenStruct.new(is_poke_ball?:id==:POKEBALL); end
  end
end
class CatchFixture
  prepend PaldeaKitakamiCrystal::ProtectCrystalMilotic
  attr_reader :charged
  def initialize(party); @party2=party; @charged=0; end
  def pbRegisterItem(idx,item,*_); @charged+=1; true; end
  def pbDisplay(line); end
end
foe=Object.new
guard=CatchFixture.new([foe])
normal=CatchFixture.new([Object.new])
Q.instance_variable_set(:@locked_milotic,foe)
check(!guard.pbRegisterItem(0,:POKEBALL) && guard.charged==0,"Special capture consumed a ball")
check(guard.pbRegisterItem(0,:POTION) && guard.charged==1,"Medicine blocked")
check(normal.pbRegisterItem(0,:POKEBALL) && normal.charged==1,"Global capture regression")
Q.instance_variable_set(:@locked_milotic,nil)
check(guard.pbRegisterItem(0,:POKEBALL),"Capture lock lingered")
puts "KITAKAMI_CRYSTAL_FIXTURE_OK (#{$count} assertions)"

check(Q.interact(:family,**family,present:yes,register:reg)==:locked,"Two submissions of the crystal")
check(!defined?(PaldeaKitakamiMasks),"Loyal Three pre-armed")
puts "WINDOWS_KITAKAMI_CRYSTAL_RULES_OK #{$count}"
