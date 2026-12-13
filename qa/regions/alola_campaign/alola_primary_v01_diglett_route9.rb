# frozen_string_literal: true
require_relative "alola_primary_v01_dimensional_lab"

module BlueAlolaV01DiglettRoute9
  P=BlueAlolaV01DimensionalLab
  X=P::X
  L=P::L
  A=BlueAlolaFirstHauPrimary
  INV=P::M::INV
  FIELD=:@blue_alola_v01_diglett_skull
  HOOK=:blue_alola_v01_diglett_skull_end
  HAU=:ALOLAN_USUM_HAU
  F=:ALOLAN_USUM_SKULL_GRUNT_WOMAN
  M=:ALOLAN_USUM_SKULL_GRUNT_MAN
  PORTS={
    into_tunnel:[6002,[88,40],12,[52,38],[52,37],2,"Alola V01: Heahea para Túnel do Diglett",[0,6050,5,1,2,0]],
    into_city:[6050,[45,28],1,[5,0],[5,1],8,"Alola V01: Túnel do Diglett para Heahea",[0,6002,52,37,8,0]],
    into_nine:[6050,[45,28],2,[23,27],[23,26],2,"Alola V01: Túnel do Diglett para Rota 9",[0,6018,34,3,4,0]],
    out_nine:[6018,[36,28],1,[35,3],[34,3],6,"Alola V01: Rota 9 para Túnel do Diglett",[0,6050,23,26,8,0]],
  }.freeze
  ACTORS={
    olivia:[6050,[45,28],3,[12,14],[12,15],8,"Alola V01: Olivia no Túnel do Diglett","NPC_USUM_Olivia"],
    skull:[6050,[45,28],4,[40,20],[40,21],8,"Alola V01: Dupla Skull no Túnel do Diglett","NPC_USUM_Skull_Grunt_Woman"],
    hau:[6050,[45,28],6,[39,21],[40,21],4,"Alola V01: Hau no Túnel do Diglett","NPC_USUM_Hau"],
    looker:[6018,[36,28],2,[33,3],[34,3],4,"Alola V01: Looker na Rota 9","NPC_DPP_Looker"],
  }.freeze
  ESCORT=[
    [:EEVEE,23,0,:RUNAWAY,[:BITE,:QUICKATTACK],nil],
    [:PIKACHU,24,0,:STATIC,[:QUICKATTACK,:ELECTROBALL],nil],
    [:NOIBAT,23,0,:INFILTRATOR,[:WINGATTACK,:BITE],nil]
  ].freeze
  STARTERS={
    "ROWLET"=>[:BRIONNE,25,0,:TORRENT,[:BUBBLEBEAM,:DISARMINGVOICE],:WATERIUMZ],
    "LITTEN"=>[:DARTRIX,25,0,:OVERGROW,[:RAZORLEAF,:PLUCK],:GRASSIUMZ],
    "POPPLIO"=>[:TORRACAT,25,0,:BLAZE,[:FIREFANG,:BITE],:FIRIUMZ],
  }.freeze
  FOES=[
    [:EKANS,23,1,:INTIMIDATE,[:BITE,:GLARE,:SCREECH,:ACID],nil],
    [:SALANDIT,23,0,:CORROSION,[:DRAGONRAGE,:SMOG,:DOUBLESLAP,:SWEETSCENT],nil]
  ].freeze
  EMPTY={olivia:false,skull:false,ether:false,looker:false,stone:false}.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Hau: Vamos batalhar lado a lado?"); end

    def state
      return nil unless P.researched?
      row=$PokemonGlobal.instance_variable_get(FIELD) || EMPTY
      return nil unless row.is_a?(Hash) && row.keys.sort==EMPTY.keys.sort &&
        row.values.all? { |v| [true,false].include?(v) } &&
        (!row[:skull] || row[:olivia]) && (!row[:ether] || row[:skull]) &&
        (!row[:looker] || row[:skull]) && (!row[:stone] || row[:looker]) &&
        [4,5].all? { |id| ($game_self_switches[[6050,id,"A"]]==true)==row[:skull] }
      row
    end
    def alter(row,key); $PokemonGlobal.instance_variable_set(FIELD,row.merge(key=>true).freeze); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01DiglettRoute9.#{key}"],[]])
    end

    def crossing?(key)
      row=state
      return false unless row && !$PokemonGlobal.surfing &&
        (![:into_nine,:out_nine].include?(key) || row[:skull]) &&
        [6002,6050,6018].all? { |i| File.file?("Data/Map#{i}.rxdata") }
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01DiglettRoute9.#{key}?"],dest,[],[]])
    end
    def into_tunnel?; crossing?(:into_tunnel); end
    def into_city?; crossing?(:into_city); end
    def into_nine?; crossing?(:into_nine); end
    def out_nine?; crossing?(:out_nine); end

    def olivia
      @outcome=:blocked
      row=state
      return unless row && owns?(:olivia)
      if row[:olivia]
        say("Olivia: Nos vemos em Konikoni.")
        return @outcome=:already_seen
      end
      say("Olivia: As Ultra Beasts não são o único motivo de ficarmos atentos. A Equipe Skull anda causando confusão.")
      say("Olivia: Quando sair do túnel, siga para Konikoni. Quero ouvir como foi a sua jornada.")
      alter(row,:olivia)
      @outcome=:seen
    end
    def skull_hint; say("O recruta não pretende deixar você passar."); end

    def build(row)
      sp,lv,g,ab,moves,item=row
      moves=moves.map { |m| m==:DOUBLESLAP && !GameData::Move.exists?(:DOUBLESLAP) ? :FURYSWIPES : m }
      return nil unless GameData::Species.exists?(sp) && GameData::Ability.exists?(ab) &&
        moves.all? { |m| GameData::Move.exists?(m) } && (!item || GameData::Item.exists?(item))
      p=Pokemon.new(sp,lv)
      p.gender=g
      p.ability=ab
      p.item=item
      p.moves=moves.map { |m| Pokemon::Move.new(m) }
      p
    end

    def skull; @outcome=fight; end
    def fight
      armed=false
      row=state
      return :unavailable unless row && row[:olivia] && !row[:skull] && owns?(:skull) && !active? &&
        !$PokemonGlobal.partner && $player.able_party.any? && !$DEBUG && $game_temp.battle_rules.empty? &&
        !BattleCreationHelperMethods.skip_battle?
      other=$game_map.events[5]
      helper=$game_map.events[6]
      return :unavailable unless other && helper && [other.x,other.y,helper.x,helper.y]==[39,20,39,21] &&
        [other.character_name,helper.character_name]==["NPC_USUM_Skull_Grunt_Man","NPC_USUM_Hau"]
      prior=BlueAlolaV01Route5Story.state
      starter=prior && STARTERS[prior["starter"]]
      return :missing_catalog unless starter && [F,M,HAU].all? { |t| GameData::TrainerType.exists?(t) }
      rivals=FOES.map { |s| build(s) }
      allies=[*ESCORT,starter].map { |s| build(s) }
      return :missing_catalog if (rivals+allies).any?(&:nil?)
      say("Hau: Eles estão bloqueando a passagem. Vamos mostrar como uma dupla de verdade batalha!")
      return :declined unless ask
      partner=NPCTrainer.new("Hau",HAU,0)
      partner.party=allies
      partner.party.each { |p| p.owner=Pokemon::Owner.new_from_trainer(partner); p.calc_stats }
      foes=[F,M].each_with_index.map do |type,i|
        t=NPCTrainer.new("Recruta",type,i)
        t.party=[rivals[i]]
        t.lose_text="Isso foi mais difícil do que eu esperava!"
        t
      end
      old_partner=$PokemonGlobal.partner
      $PokemonGlobal.partner=[HAU,"Hau",partner.id,allies]
      @active=armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("2v2","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(*foes)
      A.need(stamp==[d,true] && state==row && owns?(:skull),"unowned Diglett double-battle result")
      return :retry if d==2
      A.need(d==1,"Diglett could not prove a native victory with Hau")
      $game_self_switches[[6050,4,"A"]]=$game_self_switches[[6050,5,"A"]]=true
      alter(row,:skull)
      $game_map.need_refresh=true
      say("Os recrutas saíram. A Rota 9 está livre.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        $PokemonGlobal.partner=old_partner
        @active=false
      end
    end

    def gift(item,key,row)
      return :already_given if row[key]
      return :missing_catalog unless GameData::Item.exists?(item)
      old=INV.inventory
      unless $bag.can_add?(item,1) && $bag.add(item,1)
        A.need(INV.inventory==old,"one-time tunnel reward changed other items")
        say("Abra espaço na bolsa e fale comigo novamente.")
        return :bag_full
      end
      A.need(INV.inventory==old.merge(item=>old.fetch(item,0)+1),"incorrect tunnel gift")
      alter(row,key)
      :given
    end

    def hau
      @outcome=:blocked
      row=state
      return unless row && owns?(:hau) && row[:skull]
      @outcome=gift(:MAXETHER,:ether,row)
      say("Hau: Valeu pela ajuda! Tome este Max Ether.") if @outcome==:given
    end

    def looker
      @outcome=:blocked
      row=state
      return unless row && owns?(:looker) && row[:skull]
      unless row[:looker]
        say("Looker: Sou detetive. A cidade de Konikoni fica adiante; fique atento a pessoas se comportando de forma estranha.")
        alter(row,:looker)
        row=state
      end
      @outcome=gift(:THUNDERSTONE,:stone,row)
      say("Looker: Leve esta Thunder Stone.") if @outcome==:given
    end
  end
end
