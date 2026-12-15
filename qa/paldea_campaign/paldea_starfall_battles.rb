# frozen_string_literal: true
# Battle data for actual engine challenges. Loading does not register/change
# any shared species data, trainer data, save variables or Pokémon.
module PaldeaStarfallBattles
  TRAINERS = {segin:"Giacomo",schedar:"Mela",navi:"Atticus",ruchbah:"Ortega",caph:"Eri",
              clavell:"Clavell",penny:"Penny",guard_navi:"Youssef",guard_ruchbah:"Harrington",
              guard_caph:"Carmen"}.freeze

  def self.mon(species,level,ability=nil,moves=[],tera=nil,form=0,type=nil)
    [species,level,ability,moves.freeze,tera,form,type].freeze
  end

  BASES = {
    segin: [
      mon(:PAWNIARD,21,:DEFIANT,%i[METALCLAW FURYCUTTER AERIALACE SNARL]),
      mon(:REVAVROOM,20,:INTIMIDATE,%i[WICKEDTORQUE SWIFT METALSOUND SPINOUT],nil,5,:DARK)
    ].freeze,
    schedar: [
      mon(:TORKOAL,27,:DROUGHT,%i[FLAMEWHEEL CLEARSMOG]),
      mon(:REVAVROOM,26,:SPEEDBOOST,%i[BLAZINGTORQUE SWIFT OVERHEAT SCREECH],nil,1,:FIRE)
    ].freeze,
    navi: [
      mon(:SKUNTANK,32,:STENCH,%i[SUCKERPUNCH TOXIC VENOSHOCK]),
      mon(:MUK,32,:STENCH,%i[SLUDGEWAVE MUDSLAP]),
      mon(:REVAVROOM,33,:OVERCOAT,%i[IRONHEAD SLUDGE ASSURANCE BULLDOZE]),
      mon(:REVAVROOM,32,:TOXICDEBRIS,%i[NOXIOUSTORQUE SPINOUT SMOG FLAMECHARGE],nil,4,:POISON)
    ].freeze,
    ruchbah: [
      mon(:AZUMARILL,50,:HUGEPOWER,%i[AQUATAIL PLAYROUGH BOUNCE CHARM]),
      mon(:WIGGLYTUFF,50,:CUTECHARM,%i[BODYSLAM PLAYROUGH GYROBALL CHARM]),
      mon(:DACHSBUN,51,:WELLBAKEDBODY,%i[CRUNCH PLAYROUGH BABYDOLLEYES MUDSLAP]),
      mon(:REVAVROOM,50,:MISTYSURGE,%i[MAGICALTORQUE SPINOUT STEELROLLER CONFUSERAY],nil,2,:FAIRY)
    ].freeze,
    caph: [
      mon(:TOXICROAK,55,:ANTICIPATION,%i[POISONJAB BRICKBREAK SUCKERPUNCH]),
      mon(:PASSIMIAN,55,:RECEIVER,%i[CLOSECOMBAT ROCKTOMB SEEDBOMB]),
      mon(:LUCARIO,55,:STEADFAST,%i[DRAGONPULSE AURASPHERE DARKPULSE]),
      mon(:ANNIHILAPE,56,:VITALSPIRIT,%i[RAGEFIST CLOSECOMBAT ICEPUNCH FIREPUNCH]),
      mon(:REVAVROOM,56,:STAMINA,%i[COMBATTORQUE SPINOUT HIGHHORSEPOWER SHIFTGEAR],nil,3,:FIGHTING)
    ].freeze
  }.freeze

  # A scoped 2D encounter distribution for the five-wave manual adaptation.
  POOLS = {
    segin:[18,%i[MURKROW SANDILE ZORUA STUNKY PAWNIARD SABLEYE]],
    schedar:[23,%i[TORKOAL NUMEL FLETCHINDER HOUNDOUR LITLEO CHARCADET]],
    navi:[28,%i[CROAGUNK GRIMER FOONGUS SHROODLE SKRELP VAROOM]],
    ruchbah:[46,%i[MARILL RALTS KLEFKI FIDOUGH MIMIKYU TINKATINK]],
    caph:[50,%i[MAKUHITA MEDITITE MANKEY RIOLU PASSIMIAN FLAMIGO]]
  }.transform_values { |lv,roster| [lv,roster.freeze].freeze }.freeze

  GUARDS = {
    segin:[mon(:MURKROW,19)].freeze,
    schedar:[mon(:HOUNDOUR,25)].freeze,
    navi:[mon(:GULPIN,30),mon(:SHROODLE,31)].freeze,
    ruchbah:[mon(:MORGREM,48),mon(:HATTREM,49)].freeze,
    caph:[mon(:CROAGUNK,54),mon(:PRIMEAPE,55)].freeze
  }.freeze

  COMMON = [
    mon(:ORANGURU,60,:INNERFOCUS,%i[YAWN DREAMEATER REFLECT FOULPLAY]),
    mon(:ABOMASNOW,60,:SNOWWARNING,%i[AURORAVEIL BLIZZARD WOODHAMMER ICESHARD]),
    mon(:POLTEAGEIST,60,:WEAKARMOR,%i[SHELLSMASH SHADOWBALL SUCKERPUNCH WILLOWISP])
  ].freeze
  HOUNDOOM = mon(:HOUNDOOM,60,:FLASHFIRE,%i[DARKPULSE FIREBLAST SLUDGEBOMB THUNDERFANG])
  AMOONGUSS = mon(:AMOONGUSS,60,:EFFECTSPORE,%i[SPORE TOXIC GIGADRAIN HEX])
  GYARADOS = mon(:GYARADOS,60,:INTIMIDATE,%i[AQUATAIL CRUNCH STONEEDGE EARTHQUAKE])
  CLAVELL = {
    SPRIGATITO: (COMMON+[AMOONGUSS,GYARADOS,mon(:SKELEDIRGE,61,:BLAZE,%i[SHADOWBALL TORCHSONG EARTHPOWER SNARL],:FIRE)]).freeze,
    QUAXLY: (COMMON+[GYARADOS,HOUNDOOM,mon(:MEOWSCARADA,61,:OVERGROW,%i[SHADOWCLAW FLOWERTRICK THUNDERPUNCH PLAYROUGH],:GRASS)]).freeze,
    FUECOCO: (COMMON+[HOUNDOOM,AMOONGUSS,mon(:QUAQUAVAL,61,:TORRENT,%i[BRICKBREAK AQUASTEP AERIALACE ICESPINNER],:WATER)]).freeze
  }.freeze
  PENNY = [
    mon(:UMBREON,62,:SYNCHRONIZE,%i[DARKPULSE QUICKATTACK BABYDOLLEYES PSYCHIC]),
    mon(:VAPOREON,62,:WATERABSORB,%i[HYDROPUMP QUICKATTACK BABYDOLLEYES AURORABEAM]),
    mon(:JOLTEON,62,:QUICKFEET,%i[THUNDER QUICKATTACK BABYDOLLEYES PINMISSILE]),
    mon(:FLAREON,62,:FLASHFIRE,%i[FLAREBLITZ QUICKATTACK BABYDOLLEYES FIRESPIN]),
    mon(:LEAFEON,62,:LEAFGUARD,%i[LEAFBLADE QUICKATTACK BABYDOLLEYES XSCISSOR]),
    mon(:SYLVEON,63,:CUTECHARM,%i[MOONBLAST QUICKATTACK BABYDOLLEYES SHADOWBALL],:FAIRY)
  ].freeze

  def self.for(role,crew,starter)
    case role
    when :guard then GUARDS[crew] && [[:"guard_#{crew}",GUARDS.fetch(crew)]]
    when :boss then BASES[crew] && [[crew,BASES.fetch(crew)]]
    when :bell
      return nil unless POOLS[crew]
      level,roster=POOLS.fetch(crew)
      Array.new(5) { |i| [:wave,roster.rotate(i).map { |m| mon(m,level) }.freeze] }
    when :clavell then CLAVELL[starter] && [[:clavell,CLAVELL.fetch(starter)]]
    when :penny then [[:penny,PENNY]]
    end
  end

  def self.active_type(pokemon)
    row=@owned && @owned.find { |pk,_,_| pk.equal?(pokemon) }
    row && row[1]
  end

  def self.active_tera(pokemon)
    row=@owned && @owned.find { |pk,_,_| pk.equal?(pokemon) }
    row && row[2]
  end

  module Types
    def types(*args)
      type=PaldeaStarfallBattles.active_type(self)
      type ? [type] : super(*args)
    end
  end

  module Tera
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless index.odd? && PaldeaStarfallBattles.native_active?
      actor=@battle.battlers[index]
      tera=actor && PaldeaStarfallBattles.active_tera(actor.pokemon)
      if tera && actor.tera_type==tera
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.native_active?
    !@owned.nil?
  end

  def self.native(tag,team)
    return nil if native_active? || BattleCreationHelperMethods.skip_battle?
    return nil unless $player && $player.party.any?(&:able?) && team.is_a?(Array) && team.length.between?(1,6)
    tera=team.any? { |r| r[4] }
    return nil if tera && (!GameData::Item.exists?(:TERAORB) || !Battle.method_defined?(:pbCanTerastallize?) ||
                            !Battle::AI.method_defined?(:pbRegisterEnemySpecialAction))
    spec=team.map do |species,level,ability,moves,t,form,type|
      return nil unless GameData::Species.exists?(species) && (!ability || GameData::Ability.exists?(ability)) &&
                        moves.all? { |m| GameData::Move.exists?(m) } &&
                        [t,type].compact.all? { |x| GameData::Type.exists?(x) }
      data=GameData::Species.get_species_form(species,form)
      return nil unless data && data.species==species && data.form==form
      row={species:species,level:level,form:form,no_tera:t.nil?}
      row[:ability]=ability if ability
      row[:moves]=moves.dup unless moves.empty?
      row[:tera_type]=t if t
      row
    end
    title=TRAINERS.fetch(tag,"Equipe Star")
    type=:PALDEA_STARFALL_QA
    if !GameData::TrainerType.exists?(type)
      GameData::TrainerType.register(id:type,real_name:"Equipe Star",gender:2,base_money:0,skill_level:100)
      @registered=true
    end
    return nil unless @registered
    td=GameData::Trainer.new(id:[type,title,0],trainer_type:type,real_name:title,
      version:0,items:(tera ? [:TERAORB] : []),pokemon:spec)
    trainer=td.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |(species,level,ability,_,_,form,_),foe|
      return nil unless foe.species==species && foe.level==level && foe.form==form
      foe.ability=ability if ability
      return nil if ability && foe.ability_id!=ability
    end
    Pokemon.prepend(Types) unless Pokemon.ancestors.include?(Types)
    Battle::AI.prepend(Tera) if tera && !Battle::AI.ancestors.include?(Tera)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @owned=team.zip(trainer.party).map { |row,p| [p,row[6],row[4]].freeze }.freeze
      TrainerBattle.start_core(trainer)
    ensure
      @owned=nil
    end
  end
end
