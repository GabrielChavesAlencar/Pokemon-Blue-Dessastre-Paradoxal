# frozen_string_literal: true
require_relative "alola_primary_v01_diglett_route9"

module BlueAlolaV01KonikoniShop
  P=BlueAlolaV01DiglettRoute9
  A=P::A
  X=P::X
  L=P::L
  INV=P::INV
  FIELD=:@blue_alola_v01_olivia_note
  REWARD=:MAXPOTION
  PORTS={
    into_city:[6018,[36,28],3,[4,10],[5,10],4,"Alola V01: Rota 9 para Konikoni",[0,6005,32,67,8,0]],
    into_nine:[6005,[68,69],1,[32,68],[32,67],2,"Alola V01: Konikoni para Rota 9",[0,6018,5,10,6,0]],
    into_shop:[6005,[68,69],2,[26,42],[27,42],4,"Alola V01: Atendimento da joalheria de Olivia",[0,6100,11,13,8,0]],
    out_shop:[6100,[22,15],1,[11,14],[11,13],2,"Alola V01: Joalheria para Konikoni",[0,6005,27,42,6,0]]
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def state
      return nil unless P.state&.fetch(:looker)
      row=$PokemonGlobal.instance_variable_get(FIELD)
      row=0 if row.nil?
      row if (0..2).include?(row)
    end
    def letter_seen?; !!(state && state>=1); end

    def crossing?(key)
      return false unless state && !$PokemonGlobal.surfing && [6018,6005,6100].all? { |i| File.file?("Data/Map#{i}.rxdata") }
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      sprite,opacity=key==:into_shop ? ["NPC 28",255] : ["",0]
      e && e.character_name==sprite && e.opacity==opacity &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01KonikoniShop.#{key}?"],dest,[],[]])
    end
    def into_city?; crossing?(:into_city); end
    def into_nine?; crossing?(:into_nine); end
    def into_shop?; crossing?(:into_shop); end
    def out_shop?; crossing?(:out_shop); end

    def note
      @outcome=:blocked
      n=state
      return unless n
      actor=X.actor(6100,[22,15],2,[11,6],[11,7],8,"Alola V01: Probopass com a carta")
      return unless actor && actor.character_name=="Followers/PROBOPASS" &&
        L.exact_commands?(actor.list,[355,0],[["BlueAlolaV01KonikoniShop.note"],[]])
      if n==0
        say("Probopass entregou uma carta de Olivia.")
        say("Olivia: Siga pelo Memorial Hill e me encontre nas Ruínas da Vida para a grande prova.")
        $PokemonGlobal.instance_variable_set(FIELD,1)
      elsif n==2
        say("A mensagem de Olivia aponta para as Ruínas da Vida.")
        return @outcome=:already_given
      end
      return @outcome=:missing_catalog unless GameData::Item.exists?(REWARD)
      bag=INV.inventory
      unless $bag.can_add?(REWARD,1) && $bag.add(REWARD,1)
        A.need(INV.inventory==bag,"Probopass modified the bag despite no space")
        say("Probopass ainda guarda a Max Potion. Abra espaço e volte.")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==bag.merge(REWARD=>bag.fetch(REWARD,0)+1),"wrong reward from Probopass")
      $PokemonGlobal.instance_variable_set(FIELD,2)
      say("Probopass também entregou uma Max Potion.")
      @outcome=:given
    end
  end
end
