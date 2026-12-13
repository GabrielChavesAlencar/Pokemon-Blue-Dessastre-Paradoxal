# frozen_string_literal: true
require_relative "alola_primary_v01_route2_recon"

module BlueAlolaV01VerdantGallery
  Q=BlueAlolaV01Route2Recon
  X=BlueAlolaV01Route2Beach
  A=BlueAlolaFirstHauPrimary
  ROUTE=6011
  CAVE=6032
  R_STAND=[37,8].freeze
  V_STAND=[15,27].freeze
  def self.ready?
    st=Q.state
    return false unless st && st["seen"]
    return true unless File.exist?("Data/Map6012.rxdata")
    !!(defined?(BlueAlolaV01Route3Seam) && BlueAlolaV01Route3Seam.verified_map?)
  end
  def self.valid?(e,kind,target)
    e && e.list.map(&:code)==[111,201,412,0] &&
      e.list[0].parameters==[12,"BlueAlolaV01VerdantGallery.#{kind}?"] &&
      e.list[1].parameters==target
  end
  def self.can_enter?
    ready? && valid?(X.actor(ROUTE,[40,36],25,[37,9],R_STAND,2,"Alola V01: Rota 2 para galeria de Verdant"),
      "can_enter",[0,CAVE,*V_STAND,8,0])
  end
  def self.can_return?
    ready? && valid?(X.actor(CAVE,[36,29],1,[15,28],V_STAND,2,"Alola V01: Galeria de Verdant para Rota 2"),
      "can_return",[0,ROUTE,*R_STAND,8,0])
  end
end
