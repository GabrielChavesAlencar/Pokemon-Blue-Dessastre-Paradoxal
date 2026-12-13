# frozen_string_literal: true
require_relative "alola_primary_v01_po_town_gate"
module BlueAlolaV01ShadyClues
  T=BlueAlolaV01PoTownGate
  X=T::X
  L=T::L
  A=T::A
  INV=T::INV
  MAP=6070
  FIELD=:@blue_alola_v01_shady_clues
  CLUES={
    poison_note:"Poison Jab",
    cocoa_note:"Tapu Cocoa",
    bounsweet_note:"Bounsweet"
  }.freeze
  ANSWERS=[
    ["Qual é o golpe favorito da Plumeria?",["Poison Jab","Venoshock","Beat Up"],0],
    ["Qual Pokémon ela mais gosta?",["Golisopod","Bounsweet","Mareanie"],1],
    ["Qual bebida ela prefere?",["Moomoo Milk","Fresh Water","Tapu Cocoa"],2],
    ["Tem certeza dessas três respostas?",["Sim!","Não!"],1],
  ].freeze
  PORTS={
    into_house:[6008,[52,43],2,[26,9],[26,10],8,"Alola V01: Porta de Shady House",[0,6070,17,20,8,0]],
    out_house:[6070,[34,67],1,[17,21],[17,20],2,"Alola V01: Shady House para Po Town",[0,6008,26,10,2,0]],
    into_upper:[6070,[34,67],2,[5,6],[5,7],8,"Alola V01: Escada oeste para o andar superior",[0,6070,4,42,8,0]],
    out_upper:[6070,[34,67],3,[4,43],[4,42],2,"Alola V01: Andar superior para o térreo",[0,6070,5,7,2,0]],
  }.freeze
  ACTORS={
    poison_note:[4,[4,5],[4,6],8,"Bilhete Poison Jab",""],
    cocoa_note:[5,[29,5],[29,6],8,"Bilhete Tapu Cocoa",""],
    bounsweet_note:[6,[6,33],[6,34],8,"Bilhete Bounsweet",""],
    guard:[7,[28,42],[28,41],2,"Guarda das três senhas","NPC_USUM_Skull_Grunt_Man"],
  }.freeze

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def choose(question,options); pbMessage(question,options,options.length+1); end
    def ready?; T.open? && File.file?("Data/Map#{MAP}.rxdata"); end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n={notes:[],accepted:false} if n.nil?
      n if n.is_a?(Hash) && n.keys.sort==%i[accepted notes] && n[:notes].is_a?(Array) &&
        (n[:notes]-CLUES.keys).empty? && n[:notes].uniq==n[:notes] &&
        [true,false].include?(n[:accepted]) && (!n[:accepted] || n[:notes].length==CLUES.length)
    end
    def set(key,val); $PokemonGlobal.instance_variable_set(FIELD,state.merge(key=>val)); end
    def passwords_given?; state && state[:accepted]; end
    def port?(key)
      return false unless state
      *args,to=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01ShadyClues.#{key}?"],to,[],[]])
    end
    def into_house?; port?(:into_house); end
    def out_house?; port?(:out_house); end
    def into_upper?; port?(:into_upper); end
    def out_upper?; port?(:out_upper); end
    def owns?(k)
      id,xy,at,dir,label,sprite=ACTORS.fetch(k)
      e=X.actor(MAP,[34,67],id,xy,at,dir,"Alola V01: "+label)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01ShadyClues.#{k}"],[]])
    end
    def note(k)
      return :blocked unless state && owns?(k)
      return :already_read if state[:notes].include?(k)
      n=CLUES.fetch(k)
      say("Senha anotada: #{n}.")
      say("A Team Skull sempre responde “Não!” à última pergunta.") if k==:cocoa_note
      set(:notes,state[:notes]+[k])
      :clue
    end
    def poison_note; @outcome=note(:poison_note); end
    def cocoa_note; @outcome=note(:cocoa_note); end
    def bounsweet_note; @outcome=note(:bounsweet_note); end
    def guard; @outcome=quiz; end
    def quiz
      st=state
      return :blocked unless st && owns?(:guard)
      return :already_answered if passwords_given?
      if st[:notes].length!=CLUES.length
        say("Recruta: Você ainda não achou todos os bilhetes da casa.")
        return :missing_clues
      end
      ANSWERS.each do |question,options,wanted|
        sel=choose(question,options)
        return :declined unless (0...options.length).include?(sel)
        unless sel==wanted
          say("Recruta: Não são essas as respostas. Volte depois.")
          return :wrong
        end
      end
      return :blocked unless state==st && owns?(:guard)
      set(:accepted,true)
      say("Recruta: Então você pegou até a última resposta. Pode passar pela varanda.")
      :answered
    end
  end
end
