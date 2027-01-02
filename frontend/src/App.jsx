import { Route, Routes } from "react-router-dom";
import RutaConPermiso from "./components/RutaConPermiso";
import Arrepentimiento from "./pages/Arrepentimiento";
import Campus from "./pages/Campus";
import Configuracion from "./pages/Configuracion";
import EditarEscuela from "./pages/EditarEscuela";
import EditarPagina from "./pages/EditarPagina";
import LaEscuela from "./pages/LaEscuela";
import Interesadas from "./pages/Interesadas";
import Ingresar from "./pages/Ingresar";
import InicioApp from "./pages/InicioApp";
import ConfirmarEmail from "./pages/ConfirmarEmail";
import CrearCuenta from "./pages/CrearCuenta";
import Inscripcion from "./pages/Inscripcion";
import Landing from "./pages/Landing";
import MiFormacion from "./pages/MiFormacion";
import MisInscripciones from "./pages/MisInscripciones";
import MisTalleres from "./pages/MisTalleres";
import MiTaller from "./pages/MiTaller";
import OlvideContrasena from "./pages/OlvideContrasena";
import PackTalleres from "./pages/PackTalleres";
import Taller from "./pages/Taller";
import Talleres from "./pages/Talleres";
import NoEncontrada from "./pages/NoEncontrada";
import Panel from "./pages/Panel";
import PanelActividades from "./pages/PanelActividades";
import PanelEntregas from "./pages/PanelEntregas";
import PanelTalleres from "./pages/PanelTalleres";
import PedidosTalleres from "./pages/PedidosTalleres";
import PanelResidencias from "./pages/PanelResidencias";
import Privacidad from "./pages/Privacidad";
import Residencias from "./pages/Residencias";
import RestablecerContrasena from "./pages/RestablecerContrasena";
import Resultado from "./pages/Resultado";
import Terminos from "./pages/Terminos";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/inscripcion/:slug" element={<Inscripcion />} />
      <Route path="/escuela" element={<LaEscuela />} />
      <Route path="/residencias" element={<Residencias />} />
      <Route path="/talleres" element={<Talleres />} />
      <Route path="/talleres/packs/:slug" element={<PackTalleres />} />
      <Route path="/talleres/:slug" element={<Taller />} />
      <Route path="/mis-talleres" element={<MisTalleres />} />
      <Route path="/mis-talleres/:slug" element={<MiTaller />} />
      <Route path="/inscripciones/:id/resultado" element={<Resultado />} />
      <Route path="/mis-inscripciones" element={<MisInscripciones />} />
      <Route path="/mi-formacion/:edicionId" element={<MiFormacion />} />
      <Route
        path="/panel/interesadas"
        element={
          <RutaConPermiso permiso="puede_ver_inscripciones">
            <Interesadas />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/pagina"
        element={
          <RutaConPermiso permiso="puede_editar_pagina">
            <EditarPagina />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/escuela"
        element={
          <RutaConPermiso permiso="puede_editar_pagina">
            <EditarEscuela />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/residencias"
        element={
          <RutaConPermiso permiso="puede_gestionar_oferta">
            <PanelResidencias />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/talleres"
        element={
          <RutaConPermiso permiso="puede_gestionar_talleres">
            <PanelTalleres />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/talleres/solicitudes"
        element={
          <RutaConPermiso permiso="puede_ver_inscripciones">
            <PedidosTalleres />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/campus"
        element={
          <RutaConPermiso permiso="puede_gestionar_campus">
            <Campus />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/actividades"
        element={
          <RutaConPermiso permiso="puede_gestionar_campus">
            <PanelActividades />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel/actividades/:actividadId"
        element={
          <RutaConPermiso permiso="puede_gestionar_campus">
            <PanelEntregas />
          </RutaConPermiso>
        }
      />
      <Route path="/app" element={<InicioApp />} />
      <Route path="/ingresar" element={<Ingresar />} />
      <Route path="/crear-cuenta" element={<CrearCuenta />} />
      <Route path="/confirmar-email" element={<ConfirmarEmail />} />
      <Route path="/olvide-contrasena" element={<OlvideContrasena />} />
      <Route path="/restablecer-contrasena" element={<RestablecerContrasena />} />
      <Route path="/privacidad" element={<Privacidad />} />
      <Route path="/terminos" element={<Terminos />} />
      <Route path="/arrepentimiento" element={<Arrepentimiento />} />
      <Route
        path="/panel/configuracion"
        element={
          <RutaConPermiso permiso="puede_gestionar_oferta">
            <Configuracion />
          </RutaConPermiso>
        }
      />
      <Route
        path="/panel"
        element={
          <RutaConPermiso permiso="puede_ver_inscripciones">
            <Panel />
          </RutaConPermiso>
        }
      />
      <Route path="*" element={<NoEncontrada />} />
    </Routes>
  );
}
