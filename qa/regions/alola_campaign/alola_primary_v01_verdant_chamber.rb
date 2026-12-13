# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_final_den"

module BlueAlolaV01VerdantChamber
  D=BlueAlolaV01VerdantFinalDen
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  MAP=6097
  GALLERY=6032
  DOOR=[20,4].freeze
  FRONT=[20,5].freeze
  ARRIVAL=[11,17].freeze
  EXIT=[11,18].freeze
  PEDESTAL=[11,9].freeze
  ENTRY_NAME="Alola V01: Galeria para camara do Totem"
  EXIT_NAME="Alola V01: Camara do Totem para galeria"
  IN_TARGET=[0,MAP,*ARRIVAL,8,0].freeze
  OUT_TARGET=[0,GALLERY,*FRONT,2,0].freeze

  def self.commands?(list,method,target)
    L.exact_commands?(list,[111,201,412,0],[[12,"BlueAlolaV01VerdantChamber.#{method}?"],target,[],[]])
  end

  def self.exact_page?(e,name,pos,method,target)
    p=e && e.pages.one? && e.pages.first
    p && [e.name,e.x,e.y]==[name,*pos] && p.trigger==0 && !p.through && p.graphic.opacity==0 &&
      commands?(p.list,method,target)
  end

  def self.gallery_page?(e)
    exact_page?(e,ENTRY_NAME,DOOR,:can_enter,IN_TARGET)
  end

  def self.chamber?
    m=load_data("Data/Map6097.rxdata")
    return false unless m && [m.width,m.height]==[22,19] && m.encounter_list.empty? &&
      exact_page?(m.events[1],EXIT_NAME,EXIT,:can_return,OUT_TARGET)
    ids=m.events.keys.sort
    return true if ids==[1]
    return false unless defined?(BlueAlolaV01VerdantTotem) &&
      BlueAlolaV01VerdantTotem.exact_page?(m.events[2])
    return true if ids==[1,2]
    ids==[1,2,3] && defined?(BlueAlolaV01VerdantReward) &&
      BlueAlolaV01VerdantReward.exact_page?(m.events[3])
  rescue Errno::ENOENT
    false
  end

  def self.ready?
    r=D.state
    r && r["won"]
  end

  def self.say(line); pbMessage(line); end

  def self.can_enter?
    e=X.actor(GALLERY,[36,29],7,DOOR,FRONT,8,ENTRY_NAME)
    return false unless e && commands?(e.list,:can_enter,IN_TARGET) && !$PokemonGlobal.surfing && chamber?
    return true if ready?
    say("Ainda falta encontrar o último Pokémon escondido.")
    false
  end

  def self.can_return?
    e=X.actor(MAP,[22,19],1,EXIT,ARRIVAL,2,EXIT_NAME)
    e && ready? && commands?(e.list,:can_return,OUT_TARGET) && !$PokemonGlobal.surfing &&
      BlueAlolaV01VerdantOffer.verified_gallery?
  end
end
