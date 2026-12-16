/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { menuService } from "@web/webclient/menus/menu_service";
import { user } from "@web/core/user";
import { rpc } from "@web/core/network/rpc";
import { browser } from "@web/core/browser/browser";
import { router } from "@web/core/browser/router";

/**
 * Company-wise menu visibility.
 *
 * Filters app menus and submenus on the client based on `user.activeCompanies`,
 * and redirects away from any disallowed app (whether hidden by `company_wise_menu`
 * or server-side by `santhigiri_hms`) if the user switches companies while inside it.
 */
patch(menuService, {
    async start(env) {
        const result = await super.start(env);

        let restrictions = {};
        try {
            restrictions = (await rpc("/company_wise_menu/get_restrictions")) || {};
        } catch (error) {
            console.error("company_wise_menu: could not fetch restrictions", error);
        }
        const menuRestrictions = restrictions.menus || {};
        const actionRestrictions = restrictions.actions || {};
        const modelRestrictions = restrictions.models || {};

        const currentCompanyId = () => user.activeCompany?.id;
        const companyAllowed = (allowedCompanyIds) =>
            !allowedCompanyIds || allowedCompanyIds.includes(currentCompanyId());

        const isMenuSelfAllowed = (menuId) => companyAllowed(menuRestrictions[String(menuId)]);

        const isAllowed = (menuId) => {
            if (!menuId || menuId === "root") {
                return true;
            }
            const menu = result.getMenu(menuId);
            if (!menu) {
                return false;
            }
            if (!isMenuSelfAllowed(menuId)) {
                return false;
            }
            if (menu.appID && menu.appID !== menuId) {
                return isMenuSelfAllowed(menu.appID);
            }
            return true;
        };

        // One entry of router.current.actionStack: {action} or {model}
        const isActionStateAllowed = (state) => {
            if (state.action !== undefined && state.action !== null) {
                return companyAllowed(actionRestrictions[String(state.action)]);
            }
            if (state.model) {
                return companyAllowed(modelRestrictions[state.model]);
            }
            return true;
        };

        const originalGetApps = result.getApps.bind(result);
        result.getApps = function () {
            return originalGetApps().filter((app) => app && isAllowed(app.id));
        };

        const originalGetMenuAsTree = result.getMenuAsTree.bind(result);
        result.getMenuAsTree = function (menuID) {
            const tree = originalGetMenuAsTree(menuID);
            if (!tree) {
                return tree;
            }
            if (menuID !== "root" && !isAllowed(menuID)) {
                return { ...tree, childrenTree: [] };
            }
            if (tree.childrenTree) {
                return {
                    ...tree,
                    childrenTree: tree.childrenTree.filter((child) => child && isAllowed(child.id)),
                };
            }
            return tree;
        };

        // URL of the first app allowed for the current company. Plain "/odoo"
        // is not enough: the web client then opens the first root menu
        // without going through getApps(), which may be a restricted app.
        const allowedHomeUrl = () => {
            const app = result.getApps().find((a) => a.actionID);
            return app ? `/odoo/action-${app.actionID}` : "/odoo";
        };

        let redirecting = false;
        const redirectToAllowedApp = () => {
            if (redirecting) {
                return;
            }
            redirecting = true;
            browser.sessionStorage.removeItem("menu_id");
            const allowedApps = result.getApps();
            if (allowedApps.length) {
                Promise.resolve(originalSelectMenu(allowedApps[0])).finally(() => {
                    redirecting = false;
                });
            } else {
                redirecting = false;
            }
        };

        const originalSelectMenu = result.selectMenu.bind(result);
        result.selectMenu = async function (menu) {
            const menuObj = typeof menu === "number" ? result.getMenu(menu) : menu;
            if (!menuObj || !isAllowed(menuObj.id)) {
                redirectToAllowedApp();
                return;
            }
            return originalSelectMenu(menu);
        };

        const originalSetCurrentMenu = result.setCurrentMenu.bind(result);
        result.setCurrentMenu = function (menu) {
            const menuObj = typeof menu === "number" ? result.getMenu(menu) : menu;
            if (!menuObj || !isAllowed(menuObj.id)) {
                redirectToAllowedApp();
                return;
            }
            return originalSetCurrentMenu(menu);
        };

        // Page (re)load after a company switch: if the URL points to an
        // action/model of an app restricted to another company (whatever the
        // URL format: action-<id>, action-<xmlid>, <path>, <model>), leave
        // before the web client renders it, so the old form cannot be used.
        const actionStack = router.current.actionStack || [];
        const storedMenuId = Number(browser.sessionStorage.getItem("menu_id"));
        if (actionStack.some((state) => !isActionStateAllowed(state))) {
            browser.sessionStorage.removeItem("menu_id");
            browser.location.replace(allowedHomeUrl());
            // never resolve: nothing of the restricted page gets rendered
            return new Promise(() => {});
        }
        if (!actionStack.length && storedMenuId && !isAllowed(storedMenuId)) {
            // "/odoo" with a restricted app remembered from before the switch
            browser.sessionStorage.removeItem("menu_id");
            browser.location.replace(allowedHomeUrl());
            return new Promise(() => {});
        }
        if (storedMenuId && !isAllowed(storedMenuId)) {
            browser.sessionStorage.removeItem("menu_id");
        }

        return result;
    },
});
