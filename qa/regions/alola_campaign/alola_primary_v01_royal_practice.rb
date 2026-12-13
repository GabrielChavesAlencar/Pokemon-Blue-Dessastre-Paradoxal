# frozen_string_literal: true
require_relative "alola_primary_v01_royal_dome"
require_relative "alola_primary_v01_royal_round"

module BlueAlolaV01RoyalPractice
  D=BlueAlolaV01RoyalDome
  C=BlueAlolaV01RoyalRound
  R=BlueAlolaV01Route5Story
  A=BlueAlolaFirstHauPrimary
  FIELD=:@blue_alola_v01_royal_demo
  SIDES=["Você","Royal Mascarado","Hau","Gladion"].freeze
  MASKED=[:ROCKRUFF,0,:VITALSPIRIT,nil,[:ROCKTHROW,:BITE,:PROTECT]].freeze
  GLADION=[:TYPENULL,2,:BATTLEARMOR,nil,[:TACKLE,:PURSUIT]].freeze
  HAU={
    "ROWLET"=>[:BRIONNE,1,:TORRENT,:NORMALIUMZ,[:AQUAJET,:DISARMINGVOICE,:POUND]],
    "LITTEN"=>[:DARTRIX,0,:OVERGROW,:NORMALIUMZ,[:RAZORLEAF,:PECK,:TACKLE]],
    "POPPLIO"=>[:TORRACAT,0,:BLAZE,:NORMALIUMZ,[:FIREFANG,:LICK,:SCRATCH]],
  }.freeze

  class << self
    attr_reader :last_turn,:last_scores
    def say(line); D.say(line); end
    def choose(label,list)
      i=pbMessage(label,list+["Cancelar"],-1)
      i if i.is_a?(Integer) && i>=0 && i<list.length
    end

    def completed?
      return false unless D.introduced?
      row=$PokemonGlobal.instance_variable_get(FIELD)
      row.is_a?(Hash) && row[:rule]==C::RULESET && (1..99).include?(row[:turn]) &&
        (0..3).include?(row[:fallen]) && row[:scores].is_a?(Array) && row[:scores].length==4 &&
        row[:scores].all? { |i| (0..2).include?(i) }
    end

    def enemy(spec)
      sp,gender,ability,item,moves=spec
      moves=moves.map { |m| m==:PURSUIT && !GameData::Move.exists?(:PURSUIT) ? :PAYBACK : m }
      return nil unless GameData::Species.exists?(sp) && GameData::Ability.exists?(ability) &&
        moves.all? { |m| GameData::Move.exists?(m) } && (!item || GameData::Item.exists?(item))
      p=Pokemon.new(sp,20)
      p.gender=gender unless gender==2
      p.ability=ability
      p.item=item
      p.moves=moves.map { |id| Pokemon::Move.new(id) }
      p.heal
      p
    end

    def sample(label,mon)
      slots=mon.moves.filter_map do |m|
        g=GameData::Move.get(m.id)
        next unless g.power>0 || g.id==:PROTECT
        C::Action.new(id:g.id,name:g.name,type:g.type,power:g.power,accuracy:g.accuracy,category:g.category,
          priority:g.priority,pp:m.pp,effect:(g.id==:PROTECT ? :protect : :damage),
          spread:[:AllNearFoes,:AllNearOthers,:AllFoes].include?(g.target)).freeze
      end.freeze
      C::Fighter.new(label:label,name:mon.name,level:mon.level,types:mon.types.freeze,max_hp:mon.totalhp,hp:mon.hp,
        atk:mon.attack,defense:mon.defense,spatk:mon.spatk,spdef:mon.spdef,speed:mon.speed,actions:slots,
        z_type:(mon.item_id==:NORMALIUMZ ? :NORMAL : nil)).freeze
    end

    def invoke
      armed=false
      return :blocked unless D.introduced? && D.owns?(:demonstration) && !@active &&
        !$PokemonGlobal.surfing && $game_temp.battle_rules.empty?
      return :already_played if completed?
      able=$player.able_party
      return :no_party if able.empty?
      starter=R.state && R.state["starter"]
      return :unavailable unless HAU.key?(starter)
      foes=[MASKED,HAU.fetch(starter),GLADION].map { |row| enemy(row) }
      return :missing_catalog if foes.any?(&:nil?)
      say("Royal Mascarado: Cada equipe escolhe um Pokémon. Nesta demonstração, você pode usar ataques e Protect.")
      entry=choose("Escolha seu Pokémon:",able.map { |p| "#{p.name} · Nv. #{p.level}" })
      return :declined if entry.nil?
      start_party=Marshal.dump($player.party)
      start_bag=D::P::B::INV.inventory
      @active=armed=true
      battle=C::Round.new([able.fetch(entry),*foes].zip(SIDES).map { |p,s| sample(s,p) },
                          multiplier: ->(type,types) { Effectiveness.calculate(type,*types) })
      until battle.finished?
        return :not_completed if battle.turn>=99
        opts=battle.options(0)
        say(battle.actors.each_with_index.map { |p,i| "#{p.label}: #{p.name} #{battle.hp(i)}/#{p.max_hp} PS" }.join("\n"))
        pick=choose("Rodada #{battle.turn+1}. Escolha um golpe:",opts.map { |i| battle.action(0,i).name })
        return :declined if pick.nil?
        move=opts.fetch(pick)
        sides=battle.targets(0)
        pick=choose("Quem você quer atingir?",sides.map { |i| battle.actors.fetch(i).label })
        return :declined if pick.nil?
        z=battle.z_available?(0,move) && choose("Quer usar o Normalium Z?",["Sim","Não"])==0
        choices=[C::Choice.new(move:move,target:sides.fetch(pick),z:z),*1.upto(3).map { |i| battle.ai(i) }]
        summary=battle.step(choices)
        say(summary.join("\n")) unless summary.empty?
      end
      A.need(Marshal.dump($player.party)==start_party && D::P::B::INV.inventory==start_bag &&
        D.owns?(:demonstration) && D.introduced? && !completed?,"practice touched real inventory, Pokémon or story owner")
      @last_turn=battle.turn
      @last_scores=4.times.map { |i| battle.points(i) }.freeze
      $PokemonGlobal.instance_variable_set(FIELD,{rule:C::RULESET,turn:battle.turn,fallen:battle.fallen,
                                               scores:@last_scores}.freeze)
      winners=battle.winners.map { |i| SIDES.fetch(i) }
      say("Resultado: #{winners.join(", ")}. Gladion e Hau deixam a arena.")
      :played
    ensure
      @active=false if armed
    end
  end
end
